import math
from vec3 import Vec3

import settings as s
from block import Block

class Player:
    def __init__(self, world, pos=(0, 100, 0)):
        self.world = world
        self.pos = Vec3(pos[0], pos[1], pos[2])
        self.vel = Vec3(0, 0, 0)
        
        self.yaw = 0.0
        self.pitch = 0.0
        
        # Bounding box dimensions (width/2, height, depth/2)
        # Using a point cylinder/AABB hybrid for simplicity
        self.radius = s.PLAYER_RADIUS
        self.height = s.PLAYER_HEIGHT
        
        self.on_ground = False
        self.flying = False
        
        # Selected block
        self.selected_block = 1 # Default grass
        self.health = s.MAX_HEALTH
        
    def get_eye_pos(self):
        # Camera is slightly below the top of the head
        return self.pos + Vec3(0, self.height - 0.2, 0)
        
    def update(self, dt, inputs):
        self._handle_input(dt, inputs)
        self._apply_physics(dt)
        if self.pos.y < -10:
            self.pos.y = 100 # Reset if fallen off world
            
    def _handle_input(self, dt, inputs):
        # Movement relative to facing direction (yaw only)
        yaw_rad = math.radians(self.yaw)
        
        # Direction vectors for walking (no Y component)
        forward = Vec3(math.cos(yaw_rad), 0, math.sin(yaw_rad)).normalize()
        right = forward.cross(Vec3(0, 1, 0)).normalize()
        
        move_dir = Vec3(0, 0, 0)
        
        if inputs.get('W'): move_dir += forward
        if inputs.get('S'): move_dir -= forward
        if inputs.get('A'): move_dir -= right
        if inputs.get('D'): move_dir += right
        
        if abs(move_dir.x) > 0 or abs(move_dir.y) > 0 or abs(move_dir.z) > 0:
            move_dir = move_dir.normalize()
            speed = s.PLAYER_SPRINT_SPEED if inputs.get('SPRINT') else s.PLAYER_SPEED
            
            # Apply horizontal velocity directly for simpler controls
            self.vel.x = move_dir.x * speed
            self.vel.z = move_dir.z * speed
        else:
            # Friction
            self.vel.x *= 0.5
            self.vel.z *= 0.5
            
        if abs(self.vel.x) < 0.01: self.vel.x = 0
        if abs(self.vel.z) < 0.01: self.vel.z = 0
            
        # Jumping
        if inputs.get('SPACE') and self.on_ground:
            self.vel.y = s.PLAYER_JUMP_FORCE
            self.on_ground = False
            
    def _apply_physics(self, dt):
        # Cap dt to prevent massive jumps on lag spikes
        dt = min(dt, 0.05)
        
        # Gravity
        if not self.flying:
            self.vel.y += s.GRAVITY * dt
            
        # Collision resolution - Check each axis separately
        
        # X-axis
        self.pos.x += self.vel.x * dt
        if self._collide(self.pos):
            self.pos.x -= self.vel.x * dt # Revert
            self.vel.x = 0
            
        # Z-axis
        self.pos.z += self.vel.z * dt
        if self._collide(self.pos):
            self.pos.z -= self.vel.z * dt
            self.vel.z = 0
            
        # Y-axis
        self.pos.y += self.vel.y * dt
        self.on_ground = False
        
        if self._collide(self.pos):
            self.pos.y -= self.vel.y * dt
            if self.vel.y < 0:
                self.on_ground = True
            self.vel.y = 0
            
    def _collide(self, next_pos):
        """Simple AABB collision check with the world blocks."""
        pad = 0.001
        # Get bounds
        min_x = math.floor(next_pos.x - self.radius + pad)
        max_x = math.ceil(next_pos.x + self.radius - pad)
        min_y = math.floor(next_pos.y)
        max_y = math.ceil(next_pos.y + self.height - pad)
        min_z = math.floor(next_pos.z - self.radius + pad)
        max_z = math.ceil(next_pos.z + self.radius - pad)
        
        for y in range(min_y, max_y):
            for x in range(min_x, max_x):
                for z in range(min_z, max_z):
                    block_id = self.world.get_block(x, y, z)
                    if block_id != 0 and Block.is_solid(block_id):
                        return True
        return False
        
    def get_sight_vector(self):
        """Returns the normal vector of where the player is looking."""
        yaw_rad = math.radians(self.yaw)
        pitch_rad = math.radians(self.pitch)
        
        x = math.cos(yaw_rad) * math.cos(pitch_rad)
        y = math.sin(pitch_rad)
        z = math.sin(yaw_rad) * math.cos(pitch_rad)
        
        return Vec3(x, y, z).normalize()

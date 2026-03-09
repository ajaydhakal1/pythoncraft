import math
from pyglet.math import Mat4
from vec3 import Vec3

class Camera:
    def __init__(self, position, fov=70.0, near=0.1, far=1000.0, aspect=1280/720):
        if isinstance(position, Vec3):
            self.position = Vec3(position.x, position.y, position.z)
        else:
            self.position = Vec3(*position)
        self.pitch = 0.0  # Up/down rotation (degrees)
        self.yaw = -90.0  # Left/right rotation (degrees) - start looking along -Z

        self.fov = fov
        self.near = near
        self.far = far
        self.aspect = aspect

        # Vectors for movement calculation
        self.front = Vec3(0, 0, -1)
        self.up = Vec3(0, 1, 0)
        self.right = Vec3(1, 0, 0)
        self.world_up = Vec3(0, 1, 0)

        self._update_vectors()

    def _update_vectors(self):
        # Calculate new front vector based on pitch and yaw
        yaw_rad = math.radians(self.yaw)
        pitch_rad = math.radians(self.pitch)
        
        x = math.cos(yaw_rad) * math.cos(pitch_rad)
        y = math.sin(pitch_rad)
        z = math.sin(yaw_rad) * math.cos(pitch_rad)
        
        self.front = Vec3(x, y, z).normalize()
        # Cross product to find right and up vectors
        self.right = self.front.cross(self.world_up).normalize()
        self.up = self.right.cross(self.front).normalize()

    def process_mouse_movement(self, xoffset, yoffset, sensitivity=0.1):
        xoffset *= sensitivity
        yoffset *= sensitivity

        self.yaw += xoffset
        self.pitch += yoffset

        # Constrain pitch to avoid screen flipping
        if self.pitch > 89.0:
            self.pitch = 89.0
        if self.pitch < -89.0:
            self.pitch = -89.0

        self._update_vectors()

    def get_view_matrix(self):
        # LookAt matrix: position, target (position + front), up
        target = self.position + self.front
        
        from pyglet.math import Vec3 as PygletVec3
        
        p = PygletVec3(self.position.x, self.position.y, self.position.z)
        t = PygletVec3(target.x, target.y, target.z)
        u = PygletVec3(self.up.x, self.up.y, self.up.z)
        
        return Mat4.look_at(p, t, u)
        
    def get_projection_matrix(self, width, height):
        self.aspect = width / height
        return Mat4.perspective_projection(self.aspect, self.near, self.far, self.fov)

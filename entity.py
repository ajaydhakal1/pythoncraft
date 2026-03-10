import math
import random
from pyglet.gl import *
import pyglet
from vec3 import Vec3
import settings as s
from block import Block

class SharedCube:
    _instance = None
    
    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = SharedCube()
        return cls._instance
        
    def __init__(self):
        self.vertices = []
        self.shading = []
        
        s = 0.5 # Unit size
        faces = [
            ([s,-s,s, s,-s,-s, s,s,-s, s,s,s], 0), # R
            ([-s,-s,-s, -s,-s,s, -s,s,s, -s,s,-s], 1), # L
            ([-s,s,s, s,s,s, s,s,-s, -s,s,-s], 2), # T
            ([-s,-s,-s, s,-s,-s, s,-s,s, -s,-s,s], 3), # B
            ([-s,-s,s, s,-s,s, s,s,s, -s,s,s], 4), # F
            ([s,-s,-s, -s,-s,-s, -s,s,-s, s,s,-s], 5)  # Bk
        ]
        
        shades = [0.8, 0.8, 1.0, 0.5, 0.9, 0.9]
        
        for coords, face_idx in faces:
            self.vertices.extend(coords)
            self.shading.extend([shades[face_idx]]*4)
            
        indices = []
        for i in range(6):
            b = i*4
            indices.extend([b, b+1, b+2, b+2, b+3, b])
            
        self.num_indices = len(indices)
        
        self.vbo_v = GLuint()
        glGenBuffers(1, self.vbo_v)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_v)
        glBufferData(GL_ARRAY_BUFFER, len(self.vertices)*4, (GLfloat * len(self.vertices))(*self.vertices), GL_STATIC_DRAW)
        
        self.vbo_s = GLuint()
        glGenBuffers(1, self.vbo_s)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_s)
        glBufferData(GL_ARRAY_BUFFER, len(self.shading)*4, (GLfloat * len(self.shading))(*self.shading), GL_STATIC_DRAW)
        
        self.ibo = GLuint()
        glGenBuffers(1, self.ibo)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.ibo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, len(indices)*4, (GLuint * len(indices))(*indices), GL_STATIC_DRAW)
        
        # We don't bind VAOs here because texture buffers are per-entity

class Entity:
    def __init__(self, world, pos):
        self.world = world
        if hasattr(pos, 'x') and hasattr(pos, 'y') and hasattr(pos, 'z'):
            self.pos = Vec3(pos.x, pos.y, pos.z)
        else:
            self.pos = Vec3(pos[0], pos[1], pos[2])
        self.vel = Vec3(0, 0, 0)
        self.size = Vec3(0.5, 0.5, 0.5)
        self.on_ground = False
        self.rotation = 0.0
        self.alive = True
        self.health = 1
        self.color_tint = [1.0, 1.0, 1.0]

    def update(self, dt):
        if not self.alive: return
        
        # Physics
        dt = min(dt, 0.05)
        self.vel.y += s.GRAVITY * dt
        
        # Move X
        self.pos.x += self.vel.x * dt
        if self._collide():
            self.pos.x -= self.vel.x * dt
            self.vel.x = 0
            
        # Move Z
        self.pos.z += self.vel.z * dt
        if self._collide():
            self.pos.z -= self.vel.z * dt
            self.vel.z = 0
            
        # Move Y
        self.pos.y += self.vel.y * dt
        self.on_ground = False
        if self._collide():
            self.pos.y -= self.vel.y * dt
            if self.vel.y < 0:
                self.on_ground = True
            self.vel.y = 0
            
        # Friction
        if self.on_ground:
            self.vel.x *= 0.8
            self.vel.z *= 0.8
            
    def _collide(self):
        pad = 0.001
        min_x = math.floor(self.pos.x - self.size.x/2 + pad)
        max_x = math.ceil(self.pos.x + self.size.x/2 - pad)
        min_y = math.floor(self.pos.y + pad)
        max_y = math.ceil(self.pos.y + self.size.y - pad)
        min_z = math.floor(self.pos.z - self.size.z/2 + pad)
        max_z = math.ceil(self.pos.z + self.size.z/2 - pad)
        
        for y in range(min_y, max_y):
            for x in range(min_x, max_x):
                for z in range(min_z, max_z):
                    block_id = self.world.get_block(x, y, z)
                    if block_id != 0 and Block.is_solid(block_id):
                        return True
        return False
        
    def damage(self, amount):
        self.health -= amount
        if self.health <= 0:
            self.alive = False
            
    def cleanup(self):
        pass
        
    def draw(self, shader):
        pass

class DroppedItem(Entity):
    def __init__(self, world, pos, block_type):
        super().__init__(world, pos)
        self.block_type = block_type
        self.size = Vec3(0.25, 0.25, 0.25)
        self.rotation_speed = 90.0
        self.hover_time = 0.0
        
        # Initial pop
        self.vel.y = random.uniform(3, 5)
        self.vel.x = random.uniform(-2, 2)
        self.vel.z = random.uniform(-2, 2)
        
        # Build mini mesh
        self._build_mesh()
        
    def _build_mesh(self):
        from block import Block
        self.tex_coords = []
        
        for face_idx in range(6):
            tex_idx = Block.get_texture(self.block_type, face_idx)
            grid_size = 16
            tx = (tex_idx % grid_size) / grid_size
            ty = (tex_idx // grid_size) / grid_size
            tw = 1.0 / grid_size
            
            u0, v0 = tx + 0.001, 1.0 - ty - tw + 0.001
            u1, v1 = tx + tw - 0.001, 1.0 - ty - 0.001
            self.tex_coords.extend([u0,v0, u1,v0, u1,v1, u0,v1])
            
        self.vbo_t = GLuint()
        glGenBuffers(1, self.vbo_t)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t)
        glBufferData(GL_ARRAY_BUFFER, len(self.tex_coords)*4, (GLfloat * len(self.tex_coords))(*self.tex_coords), GL_STATIC_DRAW)
        
        self.vao = GLuint()
        glGenVertexArrays(1, self.vao)
        glBindVertexArray(self.vao)
        
        cube = SharedCube.get()
        self.num_indices = cube.num_indices
        
        glBindBuffer(GL_ARRAY_BUFFER, cube.vbo_v)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, 0)
        glEnableVertexAttribArray(0)
        
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 0, 0)
        glEnableVertexAttribArray(1)
        
        glBindBuffer(GL_ARRAY_BUFFER, cube.vbo_s)
        glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, 0, 0)
        glEnableVertexAttribArray(2)
        
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, cube.ibo)
        glBindVertexArray(0)
        
    def cleanup(self):
        glDeleteVertexArrays(1, (GLuint * 1)(self.vao))
        glDeleteBuffers(1, (GLuint * 1)(self.vbo_t))
        
    def update(self, dt):
        super().update(dt)
        self.rotation += self.rotation_speed * dt
        self.hover_time += dt * 3.0
        
    def draw(self, shader):
        if not self.alive: return
        
        # Color tint for damage (Dropped items might not use it but they are entities)
        if self.color_tint != [1.0, 1.0, 1.0]:
            self.color_tint[1] = min(1.0, self.color_tint[1] + 0.05)
            self.color_tint[2] = min(1.0, self.color_tint[2] + 0.05)
            shader['u_color_tint'] = self.color_tint
            
        # Calculate model matrix
        # Translation
        hover_offset = math.sin(self.hover_time) * 0.1
        mx = self.pos.x
        my = self.pos.y + 0.25 + hover_offset
        mz = self.pos.z
        
        from pyglet.math import Mat4, Vec3 as PygletVec3
        
        m_model = Mat4().translate(PygletVec3(mx, my, mz))
        m_model = m_model.rotate(math.radians(self.rotation), PygletVec3(0, 1, 0))
        m_model = m_model.scale(PygletVec3(0.25, 0.25, 0.25))
        
        shader['m_model'] = m_model
        
        glBindVertexArray(self.vao)
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)
        
        if self.color_tint != [1.0, 1.0, 1.0]:
            shader['u_color_tint'] = [1.0, 1.0, 1.0]

class Mob(Entity):
    def __init__(self, world, pos):
        super().__init__(world, pos)
        self.size = Vec3(0.6, 0.6, 0.6)
        
        self.move_timer = 0
        self.target_yaw = random.uniform(0, 360)
        self.move_speed = 0.0
        self.walk_cycle = 0.0
        self.health = 3
        
        self._build_mesh()
        
    def _build_mesh(self):
        from block import BlockTypes, Block
        
        # We need two sets of UVs: one for the body/legs (all PIG_SKIN), one for the head (PIG_FACE on front)
        body_uvs = []
        head_uvs = []
        
        # Faces order matches SharedCube: Right, Left, Top, Bottom, Front, Back
        for face_idx in range(6):
            # Body gets PIG_SKIN everywhere
            tex_idx_body = Block.get_texture(BlockTypes.PIG_SKIN, face_idx)
            # Head gets PIG_FACE on front (idx 4), else PIG_SKIN
            tex_idx_head = Block.get_texture(BlockTypes.PIG_FACE if face_idx == 4 else BlockTypes.PIG_SKIN, face_idx)
            
            grid_size = 16
            
            # Body UV
            tx = (tex_idx_body % grid_size) / grid_size
            ty = (tex_idx_body // grid_size) / grid_size
            tw = 1.0 / grid_size
            u0, v0 = tx + 0.001, 1.0 - ty - tw + 0.001
            u1, v1 = tx + tw - 0.001, 1.0 - ty - 0.001
            body_uvs.extend([u0,v0, u1,v0, u1,v1, u0,v1])
            
            # Head UV
            tx = (tex_idx_head % grid_size) / grid_size
            ty = (tex_idx_head // grid_size) / grid_size
            u0, v0 = tx + 0.001, 1.0 - ty - tw + 0.001
            u1, v1 = tx + tw - 0.001, 1.0 - ty - 0.001
            head_uvs.extend([u0,v0, u1,v0, u1,v1, u0,v1])
            
        self.vbo_t_body = GLuint()
        glGenBuffers(1, self.vbo_t_body)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t_body)
        glBufferData(GL_ARRAY_BUFFER, len(body_uvs)*4, (GLfloat * len(body_uvs))(*body_uvs), GL_STATIC_DRAW)
        
        self.vbo_t_head = GLuint()
        glGenBuffers(1, self.vbo_t_head)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t_head)
        glBufferData(GL_ARRAY_BUFFER, len(head_uvs)*4, (GLfloat * len(head_uvs))(*head_uvs), GL_STATIC_DRAW)
        
        self.vao = GLuint()
        glGenVertexArrays(1, self.vao)
        glBindVertexArray(self.vao)
        
        cube = SharedCube.get()
        self.num_indices = cube.num_indices
        
        glBindBuffer(GL_ARRAY_BUFFER, cube.vbo_v)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, 0)
        glEnableVertexAttribArray(0)
        
        # We'll rebind UV buffers on the fly during drawing, but enable it once
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t_body)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 0, 0)
        glEnableVertexAttribArray(1)
        
        glBindBuffer(GL_ARRAY_BUFFER, cube.vbo_s)
        glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, 0, 0)
        glEnableVertexAttribArray(2)
        
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, cube.ibo)
        glBindVertexArray(0)
        
    def cleanup(self):
        glDeleteVertexArrays(1, (GLuint * 1)(self.vao))
        glDeleteBuffers(2, (GLuint * 2)(self.vbo_t_body, self.vbo_t_head))
        

        
    def update(self, dt):
        super().update(dt)
        self.move_timer -= dt
        if self.move_timer <= 0:
            self.move_timer = random.uniform(1.0, 4.0)
            self.target_yaw = random.uniform(0, 360)
            self.move_speed = random.choice([0, 0, 2.0]) # 66% chance to stop, 33% chance to walk
            
        # Rotate towards target yaw
        diff = (self.target_yaw - self.rotation) % 360
        if diff > 180: diff -= 360
        self.rotation += diff * dt * 2.0
        
        # Move
        if self.move_speed > 0 and self.on_ground:
            yaw_rad = math.radians(self.rotation)
            self.vel.x = math.sin(yaw_rad) * self.move_speed
            self.vel.z = math.cos(yaw_rad) * self.move_speed
            
            # Simple jump over obstacles
            next_pos = Vec3(self.pos.x + self.vel.x * 0.1, self.pos.y, self.pos.z + self.vel.z * 0.1)
            # create a quick collider check for the front
            nx, nz = math.floor(next_pos.x), math.floor(next_pos.z)
            if self.world.get_block(nx, math.floor(self.pos.y), nz) != 0:
                self.vel.y = 5.0 # Jump
        elif self.on_ground:
            self.vel.x = 0
            self.walk_cycle += dt * 10.0
            
    def draw(self, shader):
        if not self.alive: return
        from pyglet.math import Mat4, Vec3 as PygletVec3
        
        # Color tint for damage
        if self.color_tint != [1.0, 1.0, 1.0]:
            # Simple recovery
            self.color_tint[1] = min(1.0, self.color_tint[1] + 0.05)
            self.color_tint[2] = min(1.0, self.color_tint[2] + 0.05)
            
        shader['u_color_tint'] = self.color_tint
            
        # Draw pig parts
        glBindVertexArray(self.vao)
        
        base_m = Mat4().translate(PygletVec3(self.pos.x, self.pos.y, self.pos.z))
        base_m = base_m.rotate(math.radians(self.rotation), PygletVec3(0, 1, 0))
        
        # Body (pink box) approx 0.8 long, 0.4 wide, 0.4 tall
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t_body)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 0, 0)
        
        body_m = base_m.translate(PygletVec3(0, 0.4, 0)).scale(PygletVec3(0.4, 0.4, 0.8))
        shader['m_model'] = body_m
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        
        # Head
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t_head)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 0, 0)
        
        head_m = base_m.translate(PygletVec3(0, 0.5, 0.4)).scale(PygletVec3(0.4, 0.4, 0.4))
        shader['m_model'] = head_m
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        
        # Legs
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_t_body)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 0, 0)
        
        waddle = math.sin(self.walk_cycle) * 20.0 if self.move_speed > 0 else 0
        leg_scale = PygletVec3(0.2, 0.3, 0.2)
        
        # Front Left
        m = base_m.translate(PygletVec3(-0.15, 0.15, 0.3)).rotate(math.radians(waddle), PygletVec3(1,0,0)).scale(leg_scale)
        shader['m_model'] = m
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        
        # Front Right
        m = base_m.translate(PygletVec3(0.15, 0.15, 0.3)).rotate(math.radians(-waddle), PygletVec3(1,0,0)).scale(leg_scale)
        shader['m_model'] = m
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        
        # Back Left
        m = base_m.translate(PygletVec3(-0.15, 0.15, -0.3)).rotate(math.radians(-waddle), PygletVec3(1,0,0)).scale(leg_scale)
        shader['m_model'] = m
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        
        # Back Right
        m = base_m.translate(PygletVec3(0.15, 0.15, -0.3)).rotate(math.radians(waddle), PygletVec3(1,0,0)).scale(leg_scale)
        shader['m_model'] = m
        glDrawElements(GL_TRIANGLES, self.num_indices, GL_UNSIGNED_INT, None)
        
        glBindVertexArray(0)
        
        # Reset color tint for background / other models
        shader['u_color_tint'] = [1.0, 1.0, 1.0]

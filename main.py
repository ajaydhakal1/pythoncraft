import pyglet
from pyglet.gl import *
import math

import settings as s
from camera import Camera
from player import Player
from world import World
from shader_program import ShaderProgram
from texture_manager import TextureManager
from ray import hit_test
from inventory import Inventory
from entity import DroppedItem

class Window(pyglet.window.Window):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.set_minimum_size(800, 600)
        self.set_exclusive_mouse(True)
        self.exclusive = True
        
        # OpenGL Settings
        glClearColor(0.5, 0.7, 1.0, 1.0) # Sky blue
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
        glCullFace(GL_BACK)
        # Enable alpha blending for transparent blocks (water/glass)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        # Game State
        self.keys = pyglet.window.key.KeyStateHandler()
        self.push_handlers(self.keys)
        self.inputs = {'W': False, 'A': False, 'S': False, 'D': False, 
                       'SPACE': False, 'SPRINT': False, 'SNEAK': False}
                       
        # Systems
        self.texture_manager = TextureManager()
        self.shader = ShaderProgram('shaders/chunk.vert', 'shaders/chunk.frag')
        
        self.world = World(self.shader.program)
        self.player = Player(self.world, pos=(4, 80, 4))
        self.camera = Camera(position=self.player.get_eye_pos())
        self.inventory = Inventory(self)
        
        # FPS counter
        self.fps_avg = 60.0
        self.fps_label = pyglet.text.Label('FPS: 0', font_size=16, 
                                           x=10, y=self.height-10, 
                                           anchor_x='left', anchor_y='top')
        
        # Crosshair
        self.crosshair = pyglet.text.Label('+', font_size=20, 
                                           x=self.width//2, y=self.height//2, 
                                           anchor_x='center', anchor_y='center')

        # Schedule update
        pyglet.clock.schedule_interval(self.update, 1.0 / s.FPS_CAP)
        
    def update(self, dt):
        """Main game loop update"""
        # Map pyglet keys to our inputs
        self.inputs['W'] = self.keys[pyglet.window.key.W]
        self.inputs['A'] = self.keys[pyglet.window.key.A]
        self.inputs['S'] = self.keys[pyglet.window.key.S]
        self.inputs['D'] = self.keys[pyglet.window.key.D]
        self.inputs['SPACE'] = self.keys[pyglet.window.key.SPACE]
        self.inputs['SPRINT'] = self.keys[pyglet.window.key.LCTRL]
        self.inputs['SNEAK'] = self.keys[pyglet.window.key.LSHIFT]
        
        # Update player physics
        self.player.update(dt, self.inputs)
        
        # Update camera
        self.camera.position = self.player.get_eye_pos()
        self.camera.yaw = self.player.yaw
        self.camera.pitch = self.player.pitch
        self.camera._update_vectors()
        
        # Check entity pickups
        for entity in self.world.entities:
            if type(entity) is DroppedItem and entity.alive and entity.hover_time > 1.0: # wait a bit before pickup
                dist = (self.player.pos - entity.pos).mag
                if dist < 1.5:
                    if self.inventory.add_item(entity.block_type):
                        entity.alive = False
        
        # Update chunks and entities
        self.world.update(dt, self.player.pos)
        
        # Update FPS
        self.fps_avg = self.fps_avg * 0.9 + (1.0 / max(dt, 0.0001)) * 0.1
        self.fps_label.text = f"FPS: {self.fps_avg:.1f}"
        self.fps_label.y = self.height - 10
        
    def on_draw(self):
        self.clear()
        
        # 3D Rendering Pass
        self.shader.use()
        
        # Bind texture atlas
        self.texture_manager.bind()
        self.shader.set_uniform_1i('u_texture_0', 0)
        
        # Set uniforms
        sky_color = [0.5, 0.7, 1.0]
        self.shader.set_uniform_3f('u_sky_color', sky_color)
        
        fog_dist = s.RENDER_DISTANCE * s.CHUNK_SIZE_X * 0.9
        self.shader.set_uniform_1f('u_fog_distance', fog_dist)
        
        # Default tint
        self.shader.set_uniform_3f('u_color_tint', [1.0, 1.0, 1.0])
        
        # Matrices
        proj_mat = self.camera.get_projection_matrix(self.width, self.height)
        view_mat = self.camera.get_view_matrix()
        
        self.shader.set_uniform_mat4('m_proj', proj_mat)
        self.shader.set_uniform_mat4('m_view', view_mat)
        
        # Default model matrix for terrain
        from pyglet.math import Mat4
        self.shader.set_uniform_mat4('m_model', Mat4())
        
        # Draw world chunks
        self.world.draw(self.player.pos)
        
        self.shader.stop()
        
        # 2D HUD Pass (disable depth testing for UI)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)
        
        self.crosshair.x = self.width // 2
        self.crosshair.y = self.height // 2
        self.crosshair.draw()
        
        self.inventory.draw(self.texture_manager)
        
        self.fps_label.draw()
        
        # Restore state
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
        
    def on_mouse_motion(self, x, y, dx, dy):
        if self.exclusive and not self.inventory.is_open:
            self.player.yaw += dx * 0.15
            self.player.pitch += dy * 0.15
            
            # Constrain pitch
            self.player.pitch = max(-89.0, min(89.0, self.player.pitch))

    def on_mouse_press(self, x, y, button, modifiers):
        if self.inventory.is_open:
            if self.inventory.on_mouse_press(x, y, button):
                return
                
        if not self.exclusive:
            self.set_exclusive_mouse(True)
            self.exclusive = True
            return
            
        vector = self.player.get_sight_vector()
        
        if button == pyglet.window.mouse.LEFT:
            # First check entities
            hit_entity = None
            closest_dist = 5.0
            for entity in self.world.entities:
                if not entity.alive or type(entity).__name__ == 'DroppedItem': continue
                
                # Simple AABB ray intersection approximation
                # We can just check distance to the line
                # Line equation: pos = start + t * dir
                dx = entity.pos.x - self.camera.position.x
                dy = entity.pos.y + entity.size.y/2 - self.camera.position.y
                dz = entity.pos.z - self.camera.position.z
                
                # Projection scalar
                t = dx*vector.x + dy*vector.y + dz*vector.z
                
                if 0 < t < closest_dist:
                    px = self.camera.position.x + t * vector.x
                    py = self.camera.position.y + t * vector.y
                    pz = self.camera.position.z + t * vector.z
                    
                    dist_to_center = math.sqrt((px - entity.pos.x)**2 + (py - (entity.pos.y + entity.size.y/2))**2 + (pz - entity.pos.z)**2)
                    if dist_to_center < max(entity.size.x, entity.size.y):
                        hit_entity = entity
                        closest_dist = t
                        
            if hit_entity:
                hit_entity.damage(1)
                hit_entity.color_tint = [1.0, 0.0, 0.0] # Flash red
                # Knockback
                hit_entity.vel.y = 4.0
                hit_entity.vel.x = vector.x * 5.0
                hit_entity.vel.z = vector.z * 5.0
                
                # If died, drop something (porkchop? using dirt for now)
                if not hit_entity.alive:
                    from block import BlockTypes
                    self.world.entities.append(DroppedItem(self.world, hit_entity.pos, BlockTypes.MEAT)) 
                return # Don't break blocks if we hit an entity
                
        block_pos, previous_pos = hit_test(self.world, self.camera.position, vector, distance=5)
        
        if button == pyglet.window.mouse.LEFT:
            if block_pos:
                # Spawn dropped item
                broken_type = self.world.get_block(*block_pos)
                if broken_type != 0:
                    item_pos = (block_pos[0] + 0.5, block_pos[1] + 0.5, block_pos[2] + 0.5)
                    self.world.entities.append(DroppedItem(self.world, item_pos, broken_type))
                    
                # Break block
                self.world.set_block(*block_pos, 0)
        elif button == pyglet.window.mouse.RIGHT:
            if previous_pos:
                # Place block
                selected_val = self.inventory.get_selected_block()
                if selected_val != 0:
                    self.world.set_block(*previous_pos, selected_val)
                    self.inventory.remove_selected_item()
                
    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        self.inventory.scroll(scroll_y)
            
    def on_key_press(self, symbol, modifiers):
        if symbol == pyglet.window.key.ESCAPE:
            self.set_exclusive_mouse(False)
            self.exclusive = False
            return pyglet.event.EVENT_HANDLED # Prevent default exit on Esc
            
        if symbol == pyglet.window.key.E:
            self.inventory.is_open = not self.inventory.is_open
            self.exclusive = not self.inventory.is_open
            self.set_exclusive_mouse(self.exclusive)
            return

        if self.inventory.is_open:
            return
            
        if symbol == pyglet.window.key.TAB:
            # Toggle flying
            self.player.flying = not self.player.flying
            if self.player.flying:
                self.player.vel.y = 0

if __name__ == '__main__':
    # Initialize Pyglet with specific OpenGL profile
    # Need context config for modern GL
    config = pyglet.gl.Config(major_version=3, minor_version=3, 
                              forward_compatible=True, profile='core',
                              depth_size=24, double_buffer=True)
                              
    window = Window(width=s.WINDOW_WIDTH, height=s.WINDOW_HEIGHT, 
                    caption=s.WINDOW_TITLE, resizable=True, config=config)
                    
    pyglet.app.run()

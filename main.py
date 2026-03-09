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
        
        # Selected block
        self.block_types = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
        self.block_index = 0
        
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
        
        # Update chunks
        self.world.update(self.player.pos)
        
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
        
        # Matrices
        proj_mat = self.camera.get_projection_matrix(self.width, self.height)
        view_mat = self.camera.get_view_matrix()
        
        self.shader.set_uniform_mat4('m_proj', proj_mat)
        self.shader.set_uniform_mat4('m_view', view_mat)
        
        # Draw world
        self.world.draw()
        
        self.shader.stop()
        
        # 2D HUD Pass (disable depth testing for UI)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)
        
        self.crosshair.x = self.width // 2
        self.crosshair.y = self.height // 2
        self.crosshair.draw()
        
        self.fps_label.draw()
        
        # Restore state
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
        
    def on_mouse_motion(self, x, y, dx, dy):
        if self.exclusive:
            self.player.yaw += dx * 0.15
            self.player.pitch += dy * 0.15
            
            # Constrain pitch
            self.player.pitch = max(-89.0, min(89.0, self.player.pitch))

    def on_mouse_press(self, x, y, button, modifiers):
        if not self.exclusive:
            self.set_exclusive_mouse(True)
            self.exclusive = True
            return
            
        # Raycast for block interaction
        vector = self.player.get_sight_vector()
        block_pos, previous_pos = hit_test(self.world, self.camera.position, vector, distance=5)
        
        if button == pyglet.window.mouse.LEFT:
            if block_pos:
                # Break block
                self.world.set_block(*block_pos, 0)
        elif button == pyglet.window.mouse.RIGHT:
            if previous_pos:
                # Place block
                selected_val = self.block_types[self.block_index]
                self.world.set_block(*previous_pos, selected_val)
                
    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        # Change selected block
        if scroll_y > 0:
            self.block_index = (self.block_index + 1) % len(self.block_types)
        elif scroll_y < 0:
            self.block_index = (self.block_index - 1) % len(self.block_types)
            
    def on_key_press(self, symbol, modifiers):
        if symbol == pyglet.window.key.ESCAPE:
            self.set_exclusive_mouse(False)
            self.exclusive = False
            return pyglet.event.EVENT_HANDLED # Prevent default exit on Esc
            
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

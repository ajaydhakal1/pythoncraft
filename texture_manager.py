import random
import numpy as np
import pyglet
from pyglet.gl import *

import settings as s

class TextureManager:
    """Generates procedural 16x16 pixel textures and packs them into a single atlas"""
    def __init__(self):
        self.atlas_size = s.TEXTURE_ATLAS_SIZE
        self.tex_size = s.TEXTURE_SIZE
        
        # 16x16 grid of 16x16 textures = 256x256 image with 4 channels (RGBA)
        pixel_width = self.atlas_size * self.tex_size
        pixel_height = self.atlas_size * self.tex_size
        self.pixels = np.zeros((pixel_height, pixel_width, 4), dtype=np.uint8)
        
        # Fill with a debug magenta color by default
        self.pixels[:, :, 0] = 255
        self.pixels[:, :, 2] = 255
        self.pixels[:, :, 3] = 255
        
        self.texture_id = None
        self._generate_textures()
        
    def _generate_textures(self):
        """Build procedural textures mapped to indices defined in block.py"""
        
        # 0: Grass Top
        self._gen_noise_tex(0, (90, 150, 60), 10)
        # 2: Dirt
        self._gen_noise_tex(2, (100, 70, 40), 15)
        # 3: Grass Side (dirt bottom, grass top)
        self._gen_grass_side(3, (100, 70, 40), (90, 150, 60))
        # 1: Stone
        self._gen_noise_tex(1, (120, 120, 120), 15)
        # 16: Cobblestone
        self._gen_cobble(16, (100, 100, 100))
        # 4: Planks
        self._gen_planks(4, (160, 120, 70))
        # 20: Wood Side
        self._gen_wood_side(20, (90, 60, 30))
        # 21: Wood Top
        self._gen_wood_top(21, (160, 120, 70))
        # 52: Leaves
        self._gen_leaves(52, (40, 120, 30))
        # 49: Glass
        self._gen_glass(49, (200, 230, 255))
        # 18: Sand
        self._gen_noise_tex(18, (220, 200, 130), 10)
        # 205: Water (Semi-transparent)
        self._gen_solid(205, (40, 100, 200, 180))
        # 7: Brick
        self._gen_brick(7, (180, 70, 50))
        # 22: Pig Skin
        self._gen_noise_tex(22, (240, 150, 150), 10)
        # 23: Pig Face
        self._gen_pig_face(23, (240, 150, 150))
        # 24: Meat
        self._gen_meat(24, (200, 50, 50))
        
        self._upload_texture()
        
    def _get_rect(self, index):
        """Get pixel bounds for a texture index in the atlas"""
        ts = self.tex_size
        tx = (index % self.atlas_size) * ts
        ty = (index // self.atlas_size) * ts
        return ty, ty+ts, tx, tx+ts
        
    def _gen_solid(self, index, rgba):
        y0, y1, x0, x1 = self._get_rect(index)
        self.pixels[y0:y1, x0:x1] = rgba
        
    def _gen_noise_tex(self, index, base_rgb, var):
        y0, y1, x0, x1 = self._get_rect(index)
        for y in range(y0, y1):
            for x in range(x0, x1):
                v = random.randint(-var, var)
                self.pixels[y, x] = [
                    max(0, min(255, base_rgb[0] + v)),
                    max(0, min(255, base_rgb[1] + v)),
                    max(0, min(255, base_rgb[2] + v)),
                    255
                ]
                
    def _gen_grass_side(self, index, dirt_rgb, grass_rgb):
        y0, y1, x0, x1 = self._get_rect(index)
        for y in range(y0, y1):
            for x in range(x0, x1):
                # Pyglet GL loads textures bottom-to-top by default unless flipped
                # The atlas Y axis might need specific handling, let's assume y=0 is top of image
                # Grass extends down 3-5 pixels
                local_y = y - y0
                grass_depth = 4 + random.randint(0, 2)
                
                base = grass_rgb if local_y < grass_depth else dirt_rgb
                v = random.randint(-10, 10)
                
                self.pixels[y, x] = [
                    max(0, min(255, base[0] + v)),
                    max(0, min(255, base[1] + v)),
                    max(0, min(255, base[2] + v)),
                    255
                ]
                
    def _gen_cobble(self, index, rgb):
        self._gen_noise_tex(index, rgb, 20)
        y0, y1, x0, x1 = self._get_rect(index)
        
        # Add mortar lines
        for _ in range(5):
            cx, cy = random.randint(2, 13), random.randint(2, 13)
            r = random.randint(1, 4)
            for y in range(max(y0, y0+cy-r), min(y1, y0+cy+r)):
                for x in range(max(x0, x0+cx-r), min(x1, x0+cx+r)):
                    # Darken
                    self.pixels[y, x, 0:3] = self.pixels[y, x, 0:3] * 0.7
                    
    def _gen_planks(self, index, rgb):
        self._gen_noise_tex(index, rgb, 10)
        y0, y1, x0, x1 = self._get_rect(index)
        
        # Horizontal lines for planks
        for y in range(0, 16, 4):
            self.pixels[y0+y, x0:x1, 0:3] = self.pixels[y0+y, x0:x1, 0:3] * 0.6
        # Vertical lines (staggered)
        for y in range(0, 16, 4):
            vx = random.randint(2, 14)
            self.pixels[y0+y:y0+y+4, x0+vx, 0:3] = self.pixels[y0+y:y0+y+4, x0+vx, 0:3] * 0.6
                
    def _gen_wood_side(self, index, rgb):
        self._gen_noise_tex(index, rgb, 15)
        y0, y1, x0, x1 = self._get_rect(index)
        
        # Vertical bark lines
        for x in range(0, 16, 2):
            darken = random.uniform(0.5, 0.8)
            self.pixels[y0:y1, x0+x, 0:3] = self.pixels[y0:y1, x0+x, 0:3] * darken
            
    def _gen_wood_top(self, index, rgb):
        self._gen_noise_tex(index, rgb, 5)
        y0, y1, x0, x1 = self._get_rect(index)
        
        # Concentric rings
        cx, cy = 8, 8
        for r in range(2, 8, 2):
            for y in range(y0, y1):
                for x in range(x0, x1):
                    dist = ((x-x0-cx)**2 + (y-y0-cy)**2)**0.5
                    if abs(dist - r) < 0.8:
                        self.pixels[y, x, 0:3] = self.pixels[y, x, 0:3] * 0.7
                        
    def _gen_leaves(self, index, rgb):
        y0, y1, x0, x1 = self._get_rect(index)
        for y in range(y0, y1):
            for x in range(x0, x1):
                if random.random() < 0.3:
                    self.pixels[y, x] = [0, 0, 0, 0] # Transparent hole
                else:
                    v = random.randint(-20, 20)
                    self.pixels[y, x] = [
                        max(0, min(255, rgb[0] + v)),
                        max(0, min(255, rgb[1] + v)),
                        max(0, min(255, rgb[2] + v)),
                        255
                    ]
                    
    def _gen_glass(self, index, rgb):
        y0, y1, x0, x1 = self._get_rect(index)
        self.pixels[y0:y1, x0:x1] = [0, 0, 0, 0] # Mostly transparent
        # Border
        self.pixels[y0:y1, x0:x0+2] = rgb + (200,)
        self.pixels[y0:y1, x1-2:x1] = rgb + (200,)
        self.pixels[y0:y0+2, x0:x1] = rgb + (200,)
        self.pixels[y1-2:y1, x0:x1] = rgb + (200,)
        # Diagonal streak
        for i in range(4, 12):
            if x0+i < x1 and y0+i < y1:
                self.pixels[y0+i, x0+i] = (255, 255, 255, 150)
                
    def _gen_brick(self, index, rgb):
        self._gen_noise_tex(index, rgb, 10)
        y0, y1, x0, x1 = self._get_rect(index)
        
        mortar = [200, 200, 200, 255]
        # Horizontal
        for y in range(3, 16, 4):
            self.pixels[y0+y, x0:x1] = mortar
        # Vertical staggered
        for y in range(0, 16, 4):
            offset = 0 if (y//4)%2 == 0 else 4
            for x in range(offset, 16, 8):
                if x < 16:
                    self.pixels[y0+y:min(y1, y0+y+4), x0+x] = mortar

    def _gen_pig_face(self, index, rgb):
        self._gen_noise_tex(index, rgb, 10)
        y0, y1, x0, x1 = self._get_rect(index)
        
        # Snout (darker pink)
        snout_color = (max(0, rgb[0]-40), max(0, rgb[1]-40), max(0, rgb[2]-40), 255)
        self.pixels[y0+8:y0+12, x0+4:x0+12] = snout_color
        
        # Snout holes (dark)
        self.pixels[y0+9:y0+11, x0+5:x0+7] = (50, 20, 20, 255)
        self.pixels[y0+9:y0+11, x0+9:x0+11] = (50, 20, 20, 255)
        
        # Eyes
        self.pixels[y0+5:y0+7, x0+2:x0+4] = (0, 0, 0, 255) # L eye
        self.pixels[y0+5:y0+7, x0+4:x0+5] = (255, 255, 255, 255) # L pupil
        
        self.pixels[y0+5:y0+7, x0+12:x0+14] = (0, 0, 0, 255) # R eye
        self.pixels[y0+5:y0+7, x0+11:x0+12] = (255, 255, 255, 255) # R pupil
        
    def _gen_meat(self, index, rgb):
        self._gen_noise_tex(index, rgb, 20)
        y0, y1, x0, x1 = self._get_rect(index)
        
        # Fat streaks (white/pink)
        fat_color = (255, 220, 220, 255)
        for _ in range(3):
            sx = random.randint(2, 10)
            sy = random.randint(2, 10)
            length = random.randint(3, 8)
            for i in range(length):
                if sx+i < 15 and sy+i < 15:
                    self.pixels[y0+sy+i, x0+sx+i] = fat_color
                if sx+i < 15 and sy+i+1 < 15:
                    self.pixels[y0+sy+i+1, x0+sx+i] = fat_color
                    
        # Border
        bone_color = (255, 255, 240, 255)
        self.pixels[y0+7:y0+9, x0+6:x0+10] = bone_color

    def _upload_texture(self):
        """Upload pixel data to OpenGL"""
        pixel_width = self.atlas_size * self.tex_size
        pixel_height = self.atlas_size * self.tex_size
        
        # Convert numpy array to flat bytes
        # Flip vertically since OpenGL expects bottom-to-top pixel data
        image_data = np.flipud(self.pixels).tobytes()
        
        import pyglet.image
        image = pyglet.image.ImageData(pixel_width, pixel_height, 'RGBA', image_data)
        self.texture = image.get_texture()
        self.texture_id = self.texture.id
        
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
        
        # Nearest neighbor filtering for pixel art look
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        
        # Clamp to edge to avoid sampling artifacts at atlas borders
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        
    def bind(self):
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.texture_id)

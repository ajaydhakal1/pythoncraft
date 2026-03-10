import pyglet
from pyglet.gl import *
import settings as s
from block import Block

class Inventory:
    def __init__(self, window):
        self.window = window
        self.is_open = False
        self.hotbar_size = 9
        self.total_size = 36
        
        # Simple list of block types, initially player has everything for testing
        # 0 index means empty slot
        self.slots = [0] * self.total_size
        for i in range(11):
            self.slots[i] = i + 1
            
        self.quantities = [64] * self.total_size
        
        self.selected_index = 0
        self.drag_index = -1 # For swapping items
        
        # HUD Resources
        self.hotbar_batch = pyglet.graphics.Batch()
        self.hotbar_rects = []
        self.item_sprites = [None] * self.total_size
        
        self.inventory_batch = pyglet.graphics.Batch()
        self.inventory_rects = []
        
        self._init_hud()
        
    def _init_hud(self):
        slot_size = 40
        padding = 5
        start_x = (s.WINDOW_WIDTH - self.hotbar_size * (slot_size + padding)) // 2
        
        # Hotbar
        for i in range(self.hotbar_size):
            x = start_x + i * (slot_size + padding)
            y = 10
            bg = pyglet.shapes.BorderedRectangle(x, y, slot_size, slot_size, 
                                          border=2, color=(50, 50, 50), 
                                          border_color=(100, 100, 100), 
                                          batch=self.hotbar_batch)
            self.hotbar_rects.append(bg)
            
        # Full Inventory (3 rows of 9)
        start_y = 10 + slot_size + padding + 20
        for row in range(3):
            for col in range(9):
                idx = self.hotbar_size + row * 9 + col
                x = start_x + col * (slot_size + padding)
                y = start_y + row * (slot_size + padding)
                bg = pyglet.shapes.BorderedRectangle(x, y, slot_size, slot_size, 
                                              border=2, color=(50, 50, 50), 
                                              border_color=(100, 100, 100), 
                                              batch=self.inventory_batch)
                self.inventory_rects.append(bg)
            
    def _update_sprites(self, texture_manager):
        slot_size = 40
        padding = 5
        start_x = (s.WINDOW_WIDTH - self.hotbar_size * (slot_size + padding)) // 2
        
        for i in range(self.total_size):
            block_type = self.slots[i]
            
            if block_type == 0:
                self.item_sprites[i] = None
                continue
                
            if i < self.hotbar_size:
                x = start_x + i * (slot_size + padding) + 4
                y = 10 + 4
                batch = self.hotbar_batch
            else:
                row = (i - self.hotbar_size) // 9
                col = (i - self.hotbar_size) % 9
                x = start_x + col * (slot_size + padding) + 4
                y = 10 + slot_size + padding + 20 + row * (slot_size + padding) + 4
                batch = self.inventory_batch
                
            size = slot_size - 8
            tex_idx = Block.get_texture(block_type, 4)
            grid_size = 16
            
            tx = (tex_idx % grid_size) * texture_manager.tex_size
            ty = (tex_idx // grid_size) * texture_manager.tex_size
            ty = texture_manager.texture.height - ty - texture_manager.tex_size
            
            region = texture_manager.texture.get_region(tx, ty, texture_manager.tex_size, texture_manager.tex_size)
            sprite = pyglet.sprite.Sprite(region, x=x, y=y, batch=batch)
            sprite.scale_x = size / texture_manager.tex_size
            sprite.scale_y = size / texture_manager.tex_size
            self.item_sprites[i] = sprite
            
    def get_selected_block(self):
        return self.slots[self.selected_index]
        
    def scroll(self, direction):
        if direction > 0:
            self.selected_index = (self.selected_index + 1) % self.hotbar_size
        else:
            self.selected_index = (self.selected_index - 1) % self.hotbar_size
            
    def add_item(self, block_type, count=1):
        for i in range(self.total_size):
            if self.slots[i] == block_type and self.quantities[i] < 64:
                self.quantities[i] += count
                self.dirty = True
                return True
                
        for i in range(self.total_size):
            if self.slots[i] == 0:
                self.slots[i] = block_type
                self.quantities[i] = count
                self.dirty = True
                return True
                
        return False
        
    def remove_selected_item(self):
        idx = self.selected_index
        if self.slots[idx] != 0:
            self.quantities[idx] -= 1
            if self.quantities[idx] <= 0:
                self.slots[idx] = 0
            self.dirty = True
                
    def draw(self, texture_manager):
        if getattr(self, 'dirty', True):
            self._update_sprites(texture_manager)
            self.dirty = False
            
        # Update selection highlight
        for i, rect in enumerate(self.hotbar_rects):
            rect.border_color = (200, 200, 200) if i == self.selected_index else (100, 100, 100)
                
        glDisable(GL_DEPTH_TEST)
        self.hotbar_batch.draw()
        if self.is_open:
            self.inventory_batch.draw()
            
            # Simple tint over screen to show inventory is open
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(0, 0, 0, 0.5)
            # Not drawing quad for now since Pyglet shapes handle shading but legacy gl doesnt work well here
        glEnable(GL_DEPTH_TEST)
        
    def on_mouse_press(self, x, y, button):
        if not self.is_open: return False
        
        slot_size = 40
        padding = 5
        start_x = (s.WINDOW_WIDTH - self.hotbar_size * (slot_size + padding)) // 2
        
        # Check hotbar
        for i in range(self.hotbar_size):
            sx = start_x + i * (slot_size + padding)
            sy = 10
            if sx <= x <= sx + slot_size and sy <= y <= sy + slot_size:
                return self._handle_slot_click(i)
                
        # Check inventory
        start_y = 10 + slot_size + padding + 20
        for row in range(3):
            for col in range(9):
                idx = self.hotbar_size + row * 9 + col
                sx = start_x + col * (slot_size + padding)
                sy = start_y + row * (slot_size + padding)
                if sx <= x <= sx + slot_size and sy <= y <= sy + slot_size:
                    return self._handle_slot_click(idx)
        return True # consume click if open
        
    def _handle_slot_click(self, idx):
        if self.drag_index == -1:
            if self.slots[idx] != 0:
                self.drag_index = idx # Pick up
        else:
            # Swap
            t_s, t_q = self.slots[idx], self.quantities[idx]
            self.slots[idx], self.quantities[idx] = self.slots[self.drag_index], self.quantities[self.drag_index]
            self.slots[self.drag_index], self.quantities[self.drag_index] = t_s, t_q
            self.drag_index = -1
            self.dirty = True
        return True

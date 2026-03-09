import pyglet
from pyglet.gl import *
import numpy as np

import settings as s
from chunk_mesh_builder import ChunkMeshBuilder

class Chunk:
    def __init__(self, world, cx, cz, generator):
        self.world = world
        self.cx = cx
        self.cz = cz
        
        # Use generator to build initial geometry array
        self.blocks = generator.generate_chunk(cx, cz)
        
        # Mesh
        self.mesh = None
        self.is_dirty = True
        
    def rebuild_mesh(self):
        """Rebuilds the OpenGL vertex list"""
        # Delete old mesh if it exists
        if self.mesh:
            self.mesh.delete()
            self.mesh = None
            
        builder = ChunkMeshBuilder()
        self.mesh = builder.build_mesh(self.world, self, self.world.shader)
        self.is_dirty = False
        
    def set_block(self, lx, ly, lz, block_type):
        """Set a block and mark chunk as dirty"""
        self.blocks[lx, ly, lz] = block_type
        self.is_dirty = True
        
    def get_block(self, lx, ly, lz):
        return self.blocks[lx, ly, lz]
        
    def draw(self):
        """Draw the chunk if it has a mesh"""
        if self.mesh:
            self.mesh.draw(pyglet.gl.GL_TRIANGLES)
            
    def destroy(self):
        """Cleanup resources"""
        if self.mesh:
            self.mesh.delete()
            self.mesh = None

import numpy as np
import pyglet
from pyglet.gl import *

import settings as s
from block import Block

class ChunkMeshBuilder:
    def __init__(self):
        # Temp buffers for building mesh
        self.vertices = []
        self.tex_coords = []
        self.shading = []

    def build_mesh(self, world, chunk, shader):
        """
        Builds the 3D mesh for a chunk.
        world: reference to the World object to check neighbor blocks.
        chunk: the Chunk object to build.
        """
        self.vertices.clear()
        self.tex_coords.clear()
        self.shading.clear()

        blocks = chunk.blocks
        cx, cz = chunk.cx, chunk.cz

        # Simple meshing - iterate through all blocks and add visible faces
        for x in range(s.CHUNK_SIZE_X):
            for y in range(s.CHUNK_SIZE_Y):
                for z in range(s.CHUNK_SIZE_Z):
                    block_id = blocks[x, y, z]
                    
                    if block_id == 0:  # Air
                        continue

                    world_x = cx * s.CHUNK_SIZE_X + x
                    world_y = y
                    world_z = cz * s.CHUNK_SIZE_Z + z

                    # Check all 6 faces: Right, Left, Top, Bottom, Front, Back
                    # Right (+X)
                    if self._is_face_visible(world, chunk, x+1, y, z, cx, cz, world_x+1, world_y, world_z):
                        self._add_face(block_id, 0, world_x, world_y, world_z)
                    # Left (-X)
                    if self._is_face_visible(world, chunk, x-1, y, z, cx, cz, world_x-1, world_y, world_z):
                        self._add_face(block_id, 1, world_x, world_y, world_z)
                    # Top (+Y)
                    if self._is_face_visible(world, chunk, x, y+1, z, cx, cz, world_x, world_y+1, world_z):
                        self._add_face(block_id, 2, world_x, world_y, world_z)
                    # Bottom (-Y)
                    if self._is_face_visible(world, chunk, x, y-1, z, cx, cz, world_x, world_y-1, world_z):
                        self._add_face(block_id, 3, world_x, world_y, world_z)
                    # Front (+Z)
                    if self._is_face_visible(world, chunk, x, y, z+1, cx, cz, world_x, world_y, world_z+1):
                        self._add_face(block_id, 4, world_x, world_y, world_z)
                    # Back (-Z)
                    if self._is_face_visible(world, chunk, x, y, z-1, cx, cz, world_x, world_y, world_z-1):
                        self._add_face(block_id, 5, world_x, world_y, world_z)

        # Create vertex list (VBO)
        num_vertices = len(self.vertices) // 3
        if num_vertices == 0:
            return None # Empty chunk

        # Create Pyglet multi-attribute vertex list
        # We need an index list for drawing quads as triangles (2 triangles per face)
        indices = []
        for i in range(num_vertices // 4):
            base = i * 4
            indices.extend([base, base+1, base+2, base+2, base+3, base])

        # Create vertex list via the shader
        vertex_list = shader.vertex_list_indexed(
            num_vertices,
            GL_TRIANGLES,
            indices,
            in_position=('f', self.vertices),
            in_tex_coords=('f', self.tex_coords),
            in_shading=('f', self.shading)
        )
        
        return vertex_list

    def _is_face_visible(self, world, chunk, lx, ly, lz, cx, cz, wx, wy, wz):
        """
        Check if a block face at world coordinates (wx,wy,wz) should be rendered.
        lx, ly, lz are local coordinates in the current chunk.
        """
        # World limits (y)
        if wy < 0 or wy >= s.CHUNK_SIZE_Y:
            return True

        # Check inside the current chunk first (faster)
        if 0 <= lx < s.CHUNK_SIZE_X and 0 <= lz < s.CHUNK_SIZE_Z:
            neighbor_id = chunk.blocks[lx, ly, lz]
            return Block.is_transparent(neighbor_id)
        
        # Out of bounds for this chunk, need to query world
        neighbor_id = world.get_block(wx, wy, wz)
        return Block.is_transparent(neighbor_id)

    def _add_face(self, block_id, face_idx, x, y, z):
        """
        Adds vertex, tex_coords, and shading data for one face.
        Face indices: 0=Right, 1=Left, 2=Top, 3=Bottom, 4=Front, 5=Back
        """
        # Texture coordinates
        tex_idx = Block.get_texture(block_id, face_idx)
        
        # Calculate UV based on texture index in atlas
        # Atlas is e.g. 16x16 grid, total 256 textures
        # Let's assume a 16x16 grid of 16x16 textures = 256x256 image
        grid_size = 16
        tex_x = (tex_idx % grid_size) / grid_size
        tex_y = (tex_idx // grid_size) / grid_size
        tex_w = 1.0 / grid_size
        tex_h = 1.0 / grid_size

        # Invert Y for OpenGL (bottom is 0)
        u0 = tex_x
        v0 = 1.0 - tex_y - tex_h
        u1 = tex_x + tex_w
        v1 = 1.0 - tex_y

        # Padding to avoid texture bleeding
        pad = 0.001
        u0 += pad
        v0 += pad
        u1 -= pad
        v1 -= pad

        # Fake lighting/shading per face
        # Top is brightest, bottom is darkest.
        shading_values = [0.8, 0.8, 1.0, 0.5, 0.9, 0.9]
        shade = shading_values[face_idx]

        # Geometry for faces
        if face_idx == 0: # Right (X+)
            v = [
                x+1, y,   z+1,
                x+1, y,   z,
                x+1, y+1, z,
                x+1, y+1, z+1
            ]
            t = [u0, v0, u1, v0, u1, v1, u0, v1]
        elif face_idx == 1: # Left (X-)
            v = [
                x, y,   z,
                x, y,   z+1,
                x, y+1, z+1,
                x, y+1, z
            ]
            t = [u0, v0, u1, v0, u1, v1, u0, v1]
        elif face_idx == 2: # Top (Y+)
            v = [
                x,   y+1, z+1,
                x+1, y+1, z+1,
                x+1, y+1, z,
                x,   y+1, z
            ]
            t = [u0, v0, u1, v0, u1, v1, u0, v1]
        elif face_idx == 3: # Bottom (Y-)
            v = [
                x,   y, z,
                x+1, y, z,
                x+1, y, z+1,
                x,   y, z+1
            ]
            t = [u0, v0, u1, v0, u1, v1, u0, v1]
        elif face_idx == 4: # Front (Z+)
            v = [
                x,   y,   z+1,
                x+1, y,   z+1,
                x+1, y+1, z+1,
                x,   y+1, z+1
            ]
            t = [u0, v0, u1, v0, u1, v1, u0, v1]
        else: # Back (Z-)
            v = [
                x+1, y,   z,
                x,   y,   z,
                x,   y+1, z,
                x+1, y+1, z
            ]
            t = [u0, v0, u1, v0, u1, v1, u0, v1]

        self.vertices.extend(v)
        self.tex_coords.extend(t)
        self.shading.extend([shade] * 4)


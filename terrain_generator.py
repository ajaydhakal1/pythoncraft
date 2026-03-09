import noise
import random
import numpy as np

from block import BlockTypes
import settings as s

class TerrainGenerator:
    def __init__(self, seed=None):
        self.seed = seed if seed is not None else random.randint(0, 10000)

    def generate_chunk(self, cx, cz):
        """
        Generate a heightmap and populate a 16x256x16 chunk area using Perlin noise.
        Returns a 3D numpy array of block IDs.
        """
        # Create empty chunk array filled with AIR
        blocks = np.zeros((s.CHUNK_SIZE_X, s.CHUNK_SIZE_Y, s.CHUNK_SIZE_Z), dtype=np.uint8)

        # Base generation parameters
        scale = 100.0
        octaves = 4
        persistence = 0.5
        lacunarity = 2.0

        for x in range(s.CHUNK_SIZE_X):
            for z in range(s.CHUNK_SIZE_Z):
                world_x = cx * s.CHUNK_SIZE_X + x
                world_z = cz * s.CHUNK_SIZE_Z + z

                # Base terrain height (2D Perlin noise)
                # Normalize noise output (-1 to 1) to (0 to 1)
                n = noise.pnoise2(world_x / scale, 
                                  world_z / scale, 
                                  octaves=octaves, 
                                  persistence=persistence, 
                                  lacunarity=lacunarity, 
                                  repeatx=1024, 
                                  repeaty=1024, 
                                  base=self.seed)
                
                # Height distribution (scale noise to world height)
                # Base height is 64, noise adds/subtracts hills up to 30 blocks
                height = int(64 + n * 30)

                # Clamp height to chunk bounds
                height = max(1, min(height, s.CHUNK_SIZE_Y - 2))

                # Water level
                water_level = 62

                # Generate vertical column
                for y in range(s.CHUNK_SIZE_Y):
                    if y == 0:
                        blocks[x, y, z] = BlockTypes.AIR # No bedrock yet, save rendering
                    elif y < height - 3:
                        blocks[x, y, z] = BlockTypes.STONE
                    elif y < height - 1:
                        blocks[x, y, z] = BlockTypes.DIRT
                    elif y == height - 1:
                        # Top layer
                        if height <= water_level + 1:
                            blocks[x, y, z] = BlockTypes.SAND
                        else:
                            blocks[x, y, z] = BlockTypes.GRASS
                    elif y < water_level:
                        # Fill area below water level with water
                        blocks[x, y, z] = BlockTypes.WATER
                    else:
                        blocks[x, y, z] = BlockTypes.AIR

                # Tree generation (basic)
                if height > water_level + 2 and blocks[x, height-1, z] == BlockTypes.GRASS:
                    # Very simple probability for a tree (e.g., 2% chance per block)
                    if random.random() < 0.02:
                        self._build_tree(blocks, x, height, z)

        return blocks

    def _build_tree(self, blocks, x, base_y, z):
        trunk_height = random.randint(4, 6)
        
        # Check bounds for safety before building
        if base_y + trunk_height + 2 >= s.CHUNK_SIZE_Y:
            return
            
        # Trunk
        for y in range(base_y, base_y + trunk_height):
            blocks[x, y, z] = BlockTypes.WOOD

        # Leaves
        leaf_start = base_y + trunk_height - 2
        for ly in range(leaf_start, base_y + trunk_height + 2):
            radius = 2 if ly < base_y + trunk_height else 1
            for lx in range(-radius, radius + 1):
                for lz in range(-radius, radius + 1):
                    # Check chunk bounds (don't let leaves spill into neighbor chunks yet to keep simple)
                    if 0 <= x + lx < s.CHUNK_SIZE_X and 0 <= z + lz < s.CHUNK_SIZE_Z:
                        # Skip corners for rounded look on outer layers
                        if abs(lx) == radius and abs(lz) == radius and (random.random() < 0.5 or ly == base_y + trunk_height + 1):
                            continue
                        
                        target_x, target_y, target_z = x + lx, ly, z + lz
                        if blocks[target_x, target_y, target_z] == BlockTypes.AIR:
                            blocks[target_x, target_y, target_z] = BlockTypes.LEAVES

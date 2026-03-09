import math
import settings as s
from chunk import Chunk
from terrain_generator import TerrainGenerator

class World:
    def __init__(self, shader):
        self.shader = shader
        self.chunks = {}  # Dictionary of (cx, cz) -> Chunk
        self.generator = TerrainGenerator(seed=s.SEED)
        
    def update(self, player_position):
        """Load and unload chunks based on player position."""
        px, py, pz = player_position.x, player_position.y, player_position.z
        
        # Player chunk coordinates
        pcx = int(px // s.CHUNK_SIZE_X)
        pcz = int(pz // s.CHUNK_SIZE_Z)
        
        # Determine chunks that should be loaded
        active_chunks = set()
        for x in range(pcx - s.RENDER_DISTANCE, pcx + s.RENDER_DISTANCE + 1):
            for z in range(pcz - s.RENDER_DISTANCE, pcz + s.RENDER_DISTANCE + 1):
                # Only load chunks within a circular radius
                if (x - pcx)**2 + (z - pcz)**2 <= s.RENDER_DISTANCE**2:
                    active_chunks.add((x, z))
                    
                    if (x, z) not in self.chunks:
                        self._load_chunk(x, z)
                        
        # Unload chunks outside render distance
        chunks_to_remove = set(self.chunks.keys()) - active_chunks
        for p in chunks_to_remove:
            self._unload_chunk(*p)
            
        # Rebuild dirty chunks (one per frame to avoid stuttering)
        for chunk in self.chunks.values():
            if chunk.is_dirty:
                chunk.rebuild_mesh()
                break # Only rebuild one per frame

    def _load_chunk(self, cx, cz):
        chunk = Chunk(self, cx, cz, self.generator)
        self.chunks[(cx, cz)] = chunk
        
        # Mark neighbors as dirty so borders are updated
        for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            neighbor = self.chunks.get((cx + dx, cz + dz))
            if neighbor:
                neighbor.is_dirty = True

    def _unload_chunk(self, cx, cz):
        chunk = self.chunks.pop((cx, cz))
        chunk.destroy()
        
    def get_block(self, wx, wy, wz):
        """Get block at world coordinates."""
        if wy < 0 or wy >= s.CHUNK_SIZE_Y:
            return 0 # Air out of bounds
            
        # Convert world pos to chunk pos
        cx = math.floor(wx / s.CHUNK_SIZE_X)
        cz = math.floor(wz / s.CHUNK_SIZE_Z)
        
        chunk = self.chunks.get((cx, cz))
        if not chunk:
            return 0 # If chunk not loaded, treat as air
            
        # Local pos inside chunk
        lx = int(wx % s.CHUNK_SIZE_X)
        ly = int(wy)
        lz = int(wz % s.CHUNK_SIZE_Z)
        
        return chunk.get_block(lx, ly, lz)
        
    def set_block(self, wx, wy, wz, block_type):
        """Set block at world coordinates."""
        if wy < 0 or wy >= s.CHUNK_SIZE_Y:
            return
            
        cx = math.floor(wx / s.CHUNK_SIZE_X)
        cz = math.floor(wz / s.CHUNK_SIZE_Z)
        
        chunk = self.chunks.get((cx, cz))
        if not chunk:
            return
            
        lx = int(wx % s.CHUNK_SIZE_X)
        ly = int(wy)
        lz = int(wz % s.CHUNK_SIZE_Z)
        
        chunk.set_block(lx, ly, lz, block_type)
        
        # If placed on chunk border, mark neighbor dirty too
        if lx == 0 and (cx - 1, cz) in self.chunks:
            self.chunks[(cx - 1, cz)].is_dirty = True
        elif lx == s.CHUNK_SIZE_X - 1 and (cx + 1, cz) in self.chunks:
            self.chunks[(cx + 1, cz)].is_dirty = True
            
        if lz == 0 and (cx, cz - 1) in self.chunks:
            self.chunks[(cx, cz - 1)].is_dirty = True
        elif lz == s.CHUNK_SIZE_Z - 1 and (cx, cz + 1) in self.chunks:
            self.chunks[(cx, cz + 1)].is_dirty = True
            
    def draw(self):
        """Render all loaded chunks."""
        for chunk in self.chunks.values():
            chunk.draw()

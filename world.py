import math
import settings as s
from chunk import Chunk
from terrain_generator import TerrainGenerator

class World:
    def __init__(self, shader):
        self.shader = shader
        self.chunks = {}  # Dictionary of (cx, cz) -> Chunk
        self.generator = TerrainGenerator(seed=s.SEED)
        self.entities = []
        
    def update(self, dt, player_position):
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
                
        # Update entities
        active_entities = []
        for entity in self.entities:
            # Distance culling
            dist_sq = (entity.pos.x - px)**2 + (entity.pos.z - pz)**2
            if dist_sq < (s.RENDER_DISTANCE * s.CHUNK_SIZE_X * 1.5)**2:
                entity.update(dt)
            
            if entity.alive:
                active_entities.append(entity)
            else:
                entity.cleanup()
                
        self.entities = active_entities

    def _load_chunk(self, cx, cz):
        chunk = Chunk(self, cx, cz, self.generator)
        self.chunks[(cx, cz)] = chunk
        
        # Spawn occasional mob
        import random
        from entity import Mob
        if random.random() < 0.2: # 20% chance per chunk
            lx = s.CHUNK_SIZE_X // 2
            lz = s.CHUNK_SIZE_Z // 2
            wx = cx * s.CHUNK_SIZE_X + lx
            wz = cz * s.CHUNK_SIZE_Z + lz
            # Find surface y
            for y in range(s.CHUNK_SIZE_Y - 1, 0, -1):
                if chunk.blocks[lx][y][lz] != 0:
                    self.entities.append(Mob(self, (wx, y + 1.5, wz)))
                    break
        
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
            
    def draw(self, player_pos):
        """Render all loaded chunks and entities near the player."""
        for chunk in self.chunks.values():
            chunk.draw()
            
        # Draw entities that are close enough
        px, py, pz = player_pos.x, player_pos.y, player_pos.z
        cull_dist_sq = (s.RENDER_DISTANCE * s.CHUNK_SIZE_X * 1.5)**2
        
        for entity in self.entities:
            dist_sq = (entity.pos.x - px)**2 + (entity.pos.z - pz)**2
            if dist_sq < cull_dist_sq:
                entity.draw(self.shader)

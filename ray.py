import math
from vec3 import Vec3

import settings as s

def hit_test(world, pos, vec, distance=5):
    """
    Line of sight search from current position.
    Returns (block, previous_block) if block is hit, else (None, None).
    """
    m = 8 # Steps per block, higher is more accurate but slower
    x, y, z = pos.x, pos.y, pos.z
    dx, dy, dz = vec.x, vec.y, vec.z
    
    previous = None
    for i in range(distance * m):
        key = (math.floor(x), math.floor(y), math.floor(z))
        block_id = world.get_block(*key)
        
        if block_id != 0:
            return key, previous
            
        previous = key
        x += dx / m
        y += dy / m
        z += dz / m
        
    return None, None

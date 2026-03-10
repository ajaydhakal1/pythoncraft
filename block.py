# pythoncraft/block.py

class BlockTypes:
    AIR = 0
    GRASS = 1
    DIRT = 2
    STONE = 3
    COBBLESTONE = 4
    PLANKS = 5
    WOOD = 6
    LEAVES = 7
    GLASS = 8
    SAND = 9
    WATER = 10
    BRICK = 11
    PIG_SKIN = 12
    PIG_FACE = 13
    MEAT = 14

class Block:
    # Right, Left, Top, Bottom, Front, Back
    # Format: block_type -> [right_tex, left_tex, top_tex, bottom_tex, front_tex, back_tex]
    # Texture index corresponds to position in texture atlas (0 = top-left, 1 = right of 0, etc.)
    
    # Simple manual mapping for 16x16 atlas (256 slots total)
    textures = {
        BlockTypes.GRASS: [3, 3, 0, 2, 3, 3],  # Grass sides, top, dirt bottom
        BlockTypes.DIRT: [2, 2, 2, 2, 2, 2],
        BlockTypes.STONE: [1, 1, 1, 1, 1, 1],
        BlockTypes.COBBLESTONE: [16, 16, 16, 16, 16, 16],
        BlockTypes.PLANKS: [4, 4, 4, 4, 4, 4],
        BlockTypes.WOOD: [20, 20, 21, 21, 20, 20], # Wood sides, top/bottom rings
        BlockTypes.LEAVES: [52, 52, 52, 52, 52, 52],
        BlockTypes.GLASS: [49, 49, 49, 49, 49, 49],
        BlockTypes.SAND: [18, 18, 18, 18, 18, 18],
        BlockTypes.WATER: [205, 205, 205, 205, 205, 205],
        BlockTypes.BRICK: [7, 7, 7, 7, 7, 7],
        BlockTypes.PIG_SKIN: [22, 22, 22, 22, 22, 22],
        BlockTypes.PIG_FACE: [23, 23, 23, 23, 23, 23],
        BlockTypes.MEAT: [24, 24, 24, 24, 24, 24]
    }

    transparent = {
        BlockTypes.AIR, BlockTypes.GLASS, BlockTypes.WATER, BlockTypes.LEAVES
    }
    
    no_collision = {
        BlockTypes.AIR, BlockTypes.WATER
    }

    @staticmethod
    def get_texture(block_type, face_index):
        if block_type in Block.textures:
            return Block.textures[block_type][face_index]
        return 0 # Fallback

    @staticmethod
    def is_transparent(block_type):
        return block_type in Block.transparent

    @staticmethod
    def is_solid(block_type):
        return block_type not in Block.no_collision

import pyglet
from pyglet.gl import *

class ShaderProgram:
    def __init__(self, vert_path, frag_path):
        self.program = self._create_program(vert_path, frag_path)
        
    def _create_program(self, vert_path, frag_path):
        # Read shader source
        with open(vert_path, 'r') as f:
            vert_src = f.read()
            
        with open(frag_path, 'r') as f:
            frag_src = f.read()
            
        # Create shaders
        vert_shader = pyglet.graphics.shader.Shader(vert_src, 'vertex')
        frag_shader = pyglet.graphics.shader.Shader(frag_src, 'fragment')
        
        # Link program
        program = pyglet.graphics.shader.ShaderProgram(vert_shader, frag_shader)
        return program
        
    def use(self):
        self.program.use()
        
    def stop(self):
        self.program.stop()
        
    def set_uniform_mat4(self, name, mat4):
        # We can set uniform blocks in Pyglet 2.0+ 
        try:
            self.program[name] = mat4
        except Exception:
            pass # Uniform might be optimized out by GLSL compiler
            
    def set_uniform_1i(self, name, value):
        try:
            self.program[name] = value
        except Exception:
            pass
            
    def set_uniform_1f(self, name, value):
        try:
            self.program[name] = value
        except Exception:
            pass
            
    def set_uniform_3f(self, name, value):
        try:
            self.program[name] = value
        except Exception:
            pass

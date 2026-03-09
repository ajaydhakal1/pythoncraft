#version 330 core

layout (location = 0) in vec3 in_position;
layout (location = 1) in vec2 in_tex_coords;
layout (location = 2) in float in_shading;

out vec2 v_tex_coords;
out float v_shading;
out float v_distance;

uniform mat4 m_proj;
uniform mat4 m_view;

void main() {
    // Model matrix is implicitly identity as chunks are pre-translated in their mesh
    vec4 world_position = vec4(in_position, 1.0);
    vec4 view_position = m_view * world_position;
    
    gl_Position = m_proj * view_position;
    
    v_tex_coords = in_tex_coords;
    v_shading = in_shading;
    
    // Distance from camera for fog
    v_distance = length(view_position.xyz);
}

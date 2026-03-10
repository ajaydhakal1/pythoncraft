#version 330 core

in vec2 v_tex_coords;
in float v_shading;
in float v_distance;

out vec4 fragColor;

uniform sampler2D u_texture_0;
uniform vec3 u_sky_color;
uniform float u_fog_distance;
uniform vec3 u_color_tint;

void main() {
    // Sample texture
    vec4 tex_color = texture(u_texture_0, v_tex_coords);
    
    // Discard transparent pixels (for leaves/glass)
    if (tex_color.a < 0.1) {
        discard;
    }
    
    // Apply face shading and tint
    tex_color.rgb *= v_shading * u_color_tint;
    
    // Calculate fog factor
    float fog_factor = clamp(v_distance / u_fog_distance, 0.0, 1.0);
    // Smoothstep for better looking fog
    fog_factor = smoothstep(0.5, 1.0, fog_factor);
    
    // Mix texture color with sky color based on fog
    vec3 final_color = mix(tex_color.rgb, u_sky_color, fog_factor);
    
    fragColor = vec4(final_color, tex_color.a);
}

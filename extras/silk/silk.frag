#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140,binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float phase;
    vec2 pointer;
    float touch;
};
layout(binding = 1) uniform sampler2D source;
void main() {
    vec2 uv=qt_TexCoord0;
    vec3 silk=texture(source,uv).rgb;
    float gray=dot(silk,vec3(.2126,.7152,.0722));
    // Compute a shallow relief normal from the weave. Light travels, UVs stay fixed.
    vec2 slope=vec2(dFdx(gray),dFdy(gray));
    vec3 normal=normalize(vec3(-slope*4.5,1.0));
    vec2 p=uv*vec2(1.778,1.);
    vec2 delta=p-pointer*vec2(1.778,1.);
    float beam=p.x-.38*p.y+.115*sin(4.3*p.y+phase*2.)-1.08-.72*sin(phase);
    vec3 halfway=normalize(vec3(.32*sin(phase*2.0),.38*cos(phase),1.));
    float specular=pow(max(0.,dot(normal,halfway)),12.);
    float shimmer=exp(-beam*beam*21.)*(.46+.54*specular);
    float diffuse=sin(5.*p.x+4.4*p.y-phase*3.)*.085;
    float soft=exp(-dot(delta,delta)*11.)*touch;
    vec3 tint=vec3(.86,1.,.96);
    float gloss=smoothstep(.02,.24,gray)*(1.-gray);
    vec3 rgb=silk*(.965+diffuse)+tint*gloss*(.19*shimmer+.125*soft);
    rgb+=vec3(.024,.033,.031)*soft*smoothstep(.005,.12,gray);
    fragColor=vec4(clamp(rgb,0.,1.),1.)*qt_Opacity;
}

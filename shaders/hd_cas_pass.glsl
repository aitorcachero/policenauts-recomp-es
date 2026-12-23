// Single-Pass Resolution-Aware De-Blur + Crisp Text Edge Tightening
// Tightens 240p->1080p/4K bilinear blur into crisp, readable 2D fonts without jagged pixels.

void main() {
    float scale_y = max(u_size.y / 240.0, 1.0);
    vec2 step1 = u_rcp * clamp(scale_y * 0.45, 1.0, 3.6);
    vec2 step2 = u_rcp * clamp(scale_y * 0.22, 0.75, 1.8);

    vec3 cM = textureLod(u_tex, v_uv, 0.0).rgb;

    vec3 cN = textureLod(u_tex, v_uv + vec2(0.0,  step1.y), 0.0).rgb;
    vec3 cS = textureLod(u_tex, v_uv + vec2(0.0, -step1.y), 0.0).rgb;
    vec3 cE = textureLod(u_tex, v_uv + vec2( step1.x, 0.0), 0.0).rgb;
    vec3 cW = textureLod(u_tex, v_uv + vec2(-step1.x, 0.0), 0.0).rgb;
    vec3 cNE = textureLod(u_tex, v_uv + vec2( step1.x,  step1.y) * 0.7, 0.0).rgb;
    vec3 cNW = textureLod(u_tex, v_uv + vec2(-step1.x,  step1.y) * 0.7, 0.0).rgb;
    vec3 cSE = textureLod(u_tex, v_uv + vec2( step1.x, -step1.y) * 0.7, 0.0).rgb;
    vec3 cSW = textureLod(u_tex, v_uv + vec2(-step1.x, -step1.y) * 0.7, 0.0).rgb;

    vec3 n1 = textureLod(u_tex, v_uv + vec2(0.0,  step2.y), 0.0).rgb;
    vec3 s1 = textureLod(u_tex, v_uv + vec2(0.0, -step2.y), 0.0).rgb;
    vec3 e1 = textureLod(u_tex, v_uv + vec2( step2.x, 0.0), 0.0).rgb;
    vec3 w1 = textureLod(u_tex, v_uv + vec2(-step2.x, 0.0), 0.0).rgb;

    vec3 mn = min(min(min(cN, cS), min(cE, cW)), min(min(min(cNE, cNW), min(cSE, cSW)), cM));
    vec3 mx = max(max(max(cN, cS), max(cE, cW)), max(max(max(cNE, cNW), max(cSE, cSW)), cM));

    vec3 blur_wide = (cN + cS + cE + cW + cNE + cNW + cSE + cSW + cM) / 9.0;
    vec3 blur_near = (n1 + s1 + e1 + w1 + cM) * 0.2;

    // Strong de-blur on edges, clamped strictly to 3x3 neighborhood to prevent halos
    vec3 sharp = cM + (cM - blur_wide) * 1.35 + (cM - blur_near) * 0.65;
    vec3 out_col = clamp(sharp, mn, mx);
    o = vec4(clamp(out_col, 0.0, 1.0), 1.0);
}

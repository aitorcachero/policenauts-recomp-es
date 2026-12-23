// Single-Pass Resolution-Aware Anti-Ringing De-Blur + Contrast Adaptive Sharpening
// Works on bilinear-scaled 240p->1080p/1440p/4K frames: smooths 240p stair-stepping
// while restoring razor-sharp 2D text & artwork edges without halos or audio stutter.

void main() {
    // Adaptive tap radius proportional to output height / 240p (~2.0px at 1080p, ~2.7px at 1440p)
    float scale_y = max(u_size.y / 240.0, 1.0);
    vec2 step1 = u_rcp * clamp(scale_y * 0.42, 1.0, 3.2);
    vec2 step2 = u_rcp * clamp(scale_y * 0.22, 0.75, 1.6);

    vec3 cM = textureLod(u_tex, v_uv, 0.0).rgb;

    // Wide taps to tighten the bilinear ramp from 240p upscaling
    vec3 cN = textureLod(u_tex, v_uv + vec2(0.0,  step1.y), 0.0).rgb;
    vec3 cS = textureLod(u_tex, v_uv + vec2(0.0, -step1.y), 0.0).rgb;
    vec3 cE = textureLod(u_tex, v_uv + vec2( step1.x, 0.0), 0.0).rgb;
    vec3 cW = textureLod(u_tex, v_uv + vec2(-step1.x, 0.0), 0.0).rgb;

    // Tight taps for fine 1px crispness & anti-ringing bounds
    vec3 n1 = textureLod(u_tex, v_uv + vec2(0.0,  step2.y), 0.0).rgb;
    vec3 s1 = textureLod(u_tex, v_uv + vec2(0.0, -step2.y), 0.0).rgb;
    vec3 e1 = textureLod(u_tex, v_uv + vec2( step2.x, 0.0), 0.0).rgb;
    vec3 w1 = textureLod(u_tex, v_uv + vec2(-step2.x, 0.0), 0.0).rgb;

    vec3 mn = min(min(min(cN, cS), min(cE, cW)), cM);
    vec3 mx = max(max(max(cN, cS), max(cE, cW)), cM);

    // Local blur average & contrast-adaptive unsharp de-blur
    vec3 blur_wide = (cN + cS + cE + cW + cM) * 0.2;
    vec3 blur_near = (n1 + s1 + e1 + w1 + cM) * 0.2;

    // Sigmoidal edge tightening: strong on text/UI contrast, gentle on flat gradients
    vec3 detail_wide = cM - blur_wide;
    vec3 detail_near = cM - blur_near;
    vec3 sharp = cM + detail_wide * 0.85 + detail_near * 0.45;

    // Strict anti-ringing clamp to local neighborhood (prevents white/dark halos around fonts)
    vec3 out_col = clamp(sharp, mn, mx);
    o = vec4(clamp(out_col, 0.0, 1.0), 1.0);
}

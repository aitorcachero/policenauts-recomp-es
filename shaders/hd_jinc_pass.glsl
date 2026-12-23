// Pass 1: 16-tap Bicubic Catmull-Rom (with anti-ringing clamp)
// Smooths 240p/480p PS1 artwork & 2D fonts to 1080p/4K without bilinear mud or jagged pixels.

vec4 cubic_weights(float x) {
    float x2 = x * x;
    float x3 = x2 * x;
    // Catmull-Rom (B=0, C=0.5) - crispest spline for text & 2D art
    vec4 w;
    w.x = -0.5 * x3 + x2 - 0.5 * x;
    w.y =  1.5 * x3 - 2.5 * x2 + 1.0;
    w.z = -1.5 * x3 + 2.0 * x2 + 0.5 * x;
    w.w =  0.5 * x3 - 0.5 * x2;
    return w;
}

vec3 fetch_px(ivec2 c, ivec2 sz) {
    return texelFetch(u_tex, clamp(c, ivec2(0), sz - 1), 0).rgb;
}

void main() {
    ivec2 sz = textureSize(u_tex, 0);
    if (sz.y > 600) {
        o = vec4(textureLod(u_tex, v_uv, 0.0).rgb, 1.0);
        return;
    }

    vec2 pos = v_uv * vec2(sz) - 0.5;
    ivec2 ip = ivec2(floor(pos));
    vec2 f = fract(pos);

    vec4 wx = cubic_weights(f.x);
    vec4 wy = cubic_weights(f.y);

    vec3 col = vec3(0.0);
    vec3 mn = vec3(1e9);
    vec3 mx = vec3(-1e9);

    for (int j = -1; j <= 2; ++j) {
        vec3 row = vec3(0.0);
        for (int i = -1; i <= 2; ++i) {
            vec3 s = fetch_px(ip + ivec2(i, j), sz);
            if (i >= 0 && i <= 1 && j >= 0 && j <= 1) {
                mn = min(mn, s);
                mx = max(mx, s);
            }
            float w = (i == -1) ? wx.x : (i == 0) ? wx.y : (i == 1) ? wx.z : wx.w;
            row += s * w;
        }
        float w_y = (j == -1) ? wy.x : (j == 0) ? wy.y : (j == 1) ? wy.z : wy.w;
        col += row * w_y;
    }

    // Anti-ringing clamp to local 2x2 texel bounds (zero halo around text)
    col = clamp(col, mn, mx);
    o = vec4(clamp(col, 0.0, 1.0), 1.0);
}

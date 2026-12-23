// Hyllian xBR-lv2 HD Pixel-Art & Font Upscaler (GLSL 330)
// Upscales 240p/480p PS1 2D fonts and artwork to crisp HD without blur or jagged pixels.

const float coef = 2.0;
const float y_weight = 48.0;
const float u_weight = 7.0;
const float v_weight = 6.0;
const mat3 yuv = mat3(
    0.299, 0.587, 0.114,
   -0.169, -0.331, 0.499,
    0.499, -0.418, -0.0813
);

float df(vec3 A, vec3 B) {
    vec3 d = abs((A - B) * yuv);
    return d.x * y_weight + d.y * u_weight + d.z * v_weight;
}

bool eq(vec3 A, vec3 B) {
    return df(A, B) < 15.0;
}

vec4 df4(vec4 a, vec4 b) {
    return abs(a - b);
}

vec3 fetch_px(ivec2 coord, ivec2 sz) {
    return texelFetch(u_tex, clamp(coord, ivec2(0), sz - 1), 0).rgb;
}

void main() {
    ivec2 sz = textureSize(u_tex, 0);

    // If internal resolution is already > 600px tall, apply crisp CAS sharpening
    if (sz.y > 600) {
        vec3 cM = textureLod(u_tex, v_uv, 0.0).rgb;
        vec3 cN = textureLod(u_tex, v_uv + vec2(0.0, u_rcp.y), 0.0).rgb;
        vec3 cS = textureLod(u_tex, v_uv - vec2(0.0, u_rcp.y), 0.0).rgb;
        vec3 cE = textureLod(u_tex, v_uv + vec2(u_rcp.x, 0.0), 0.0).rgb;
        vec3 cW = textureLod(u_tex, v_uv - vec2(u_rcp.x, 0.0), 0.0).rgb;
        vec3 mn = min(min(min(cN, cS), min(cE, cW)), cM);
        vec3 mx = max(max(max(cN, cS), max(cE, cW)), cM);
        vec3 amp = clamp(min(mn, 2.0 - mx) / (mx + 1e-4), 0.0, 1.0);
        vec3 w = -amp * 0.18;
        o = vec4(clamp((cM + (cN + cS + cE + cW) * w) / (1.0 + 4.0 * w), 0.0, 1.0), 1.0);
        return;
    }

    vec2 texcoord = v_uv * vec2(sz);
    ivec2 p = ivec2(floor(texcoord));
    vec2 fp = fract(texcoord);

    // 5x5 neighborhood centered at p
    vec3 A1 = fetch_px(p + ivec2(-1, -2), sz);
    vec3 B1 = fetch_px(p + ivec2( 0, -2), sz);
    vec3 C1 = fetch_px(p + ivec2( 1, -2), sz);

    vec3 A0 = fetch_px(p + ivec2(-2, -1), sz);
    vec3 A  = fetch_px(p + ivec2(-1, -1), sz);
    vec3 B  = fetch_px(p + ivec2( 0, -1), sz);
    vec3 C  = fetch_px(p + ivec2( 1, -1), sz);
    vec3 C4 = fetch_px(p + ivec2( 2, -1), sz);

    vec3 D0 = fetch_px(p + ivec2(-2,  0), sz);
    vec3 D  = fetch_px(p + ivec2(-1,  0), sz);
    vec3 E  = fetch_px(p + ivec2( 0,  0), sz);
    vec3 F  = fetch_px(p + ivec2( 1,  0), sz);
    vec3 F4 = fetch_px(p + ivec2( 2,  0), sz);

    vec3 G0 = fetch_px(p + ivec2(-2,  1), sz);
    vec3 G  = fetch_px(p + ivec2(-1,  1), sz);
    vec3 H  = fetch_px(p + ivec2( 0,  1), sz);
    vec3 I  = fetch_px(p + ivec2( 1,  1), sz);
    vec3 I4 = fetch_px(p + ivec2( 2,  1), sz);

    vec3 G5 = fetch_px(p + ivec2(-1,  2), sz);
    vec3 H5 = fetch_px(p + ivec2( 0,  2), sz);
    vec3 I5 = fetch_px(p + ivec2( 1,  2), sz);

    // 4-quadrant weights: 0=BR (F,H,I), 1=TR (B,F,C), 2=TL (D,B,A), 3=BL (H,D,G)
    // Using symmetric xBR-lv2 edge detection per quadrant
    vec3 res = E;

    // Quadrant selection by subpixel coordinate fp in [0,1)^2
    // Map current quadrant to canonical BR (right=P1, down=P2, diag=P3)
    vec3 P0, P1, P2, P3;
    vec3 Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8;
    vec2 qf;

    if (fp.x >= 0.5 && fp.y >= 0.5) {
        // Bottom-Right
        qf = vec2(fp.x - 0.5, fp.y - 0.5);
        P0 = E; P1 = F; P2 = H; P3 = I;
        Q1 = C; Q2 = G; Q3 = F4; Q4 = I4; Q5 = H5; Q6 = I5; Q7 = B; Q8 = D;
    } else if (fp.x >= 0.5 && fp.y < 0.5) {
        // Top-Right (rotate -90)
        qf = vec2(0.5 - fp.y, fp.x - 0.5);
        P0 = E; P1 = B; P2 = F; P3 = C;
        Q1 = A; Q2 = I; Q3 = B1; Q4 = C1; Q5 = F4; Q6 = C4; Q7 = D; Q8 = H;
    } else if (fp.x < 0.5 && fp.y < 0.5) {
        // Top-Left (rotate 180)
        qf = vec2(0.5 - fp.x, 0.5 - fp.y);
        P0 = E; P1 = D; P2 = B; P3 = A;
        Q1 = G; Q2 = C; Q3 = D0; Q4 = A0; Q5 = B1; Q6 = A1; Q7 = H; Q8 = F;
    } else {
        // Bottom-Left (rotate +90)
        qf = vec2(fp.y - 0.5, 0.5 - fp.x);
        P0 = E; P1 = H; P2 = D; P3 = G;
        Q1 = I; Q2 = A; Q3 = H5; Q4 = G5; Q5 = D0; Q6 = G0; Q7 = F; Q8 = B;
    }

    float d_e_q1 = df(P0, Q1);
    float d_e_q2 = df(P0, Q2);
    float d_p3_q6 = df(P3, Q6);
    float d_p3_q4 = df(P3, Q4);
    float d_p1_p2 = df(P1, P2);

    float d_p2_q8 = df(P2, Q8);
    float d_p2_q5 = df(P2, Q5);
    float d_p1_q3 = df(P1, Q3);
    float d_p1_q7 = df(P1, Q7);
    float d_e_p3  = df(P0, P3);

    float e_val = d_e_q1 + d_e_q2 + d_p3_q6 + d_p3_q4 + 4.0 * d_p1_p2;
    float i_val = d_p2_q8 + d_p2_q5 + d_p1_q3 + d_p1_q7 + 4.0 * d_e_p3;

    bool edr = (e_val < i_val) && (!eq(P0, P1) && !eq(P0, P2));
    if (edr) {
        bool edr_left  = (coef * df(P1, Q1) <= df(P2, Q2)) && !eq(P0, Q2) && !eq(P1, Q7);
        bool edr_up    = (coef * df(P2, Q2) <= df(P1, Q1)) && !eq(P0, Q1) && !eq(P2, Q8);

        vec3 px = (df(P0, P1) <= df(P0, P2)) ? P1 : P2;

        // Smooth edge threshold scaled to output pixel size
        float px_w = max(length(vec2(sz) / u_size), 0.15);
        float d45  = (qf.x + qf.y) - 0.5;
        float d2l  = (qf.x + 2.0 * qf.y) - 1.0;
        float d2u  = (2.0 * qf.x + qf.y) - 1.0;

        float dist = d45;
        if (edr_left && !edr_up) dist = max(d45, d2l * 0.7071);
        else if (edr_up && !edr_left) dist = max(d45, d2u * 0.7071);

        float alpha = smoothstep(-px_w * 0.6, px_w * 0.6, dist);
        res = mix(P0, px, alpha);
    }

    o = vec4(clamp(res, 0.0, 1.0), 1.0);
}

// Hyllian xBR-lv2 HD Pixel-Art & Font Upscaler (GLSL 330)
// Reconstructs the 320x240 PS1 pixel grid from the window-sized source texture
// and upscales 2D fonts & artwork with smooth vector-like curves at 1080p/4K.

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
    return df(A, B) < 18.0;
}

vec3 fetch_vpx(ivec2 coord, vec2 vsz) {
    vec2 uv = (clamp(vec2(coord), vec2(0.0), vsz - 1.0) + 0.5) / vsz;
    return textureLod(u_tex, uv, 0.0).rgb;
}

void main() {
    vec2 vsz = vec2(320.0, 240.0);
    vec2 texcoord = v_uv * vsz;
    ivec2 p = ivec2(floor(texcoord));
    vec2 fp = fract(texcoord);

    vec3 A1 = fetch_vpx(p + ivec2(-1, -2), vsz);
    vec3 B1 = fetch_vpx(p + ivec2( 0, -2), vsz);
    vec3 C1 = fetch_vpx(p + ivec2( 1, -2), vsz);

    vec3 A0 = fetch_vpx(p + ivec2(-2, -1), vsz);
    vec3 A  = fetch_vpx(p + ivec2(-1, -1), vsz);
    vec3 B  = fetch_vpx(p + ivec2( 0, -1), vsz);
    vec3 C  = fetch_vpx(p + ivec2( 1, -1), vsz);
    vec3 C4 = fetch_vpx(p + ivec2( 2, -1), vsz);

    vec3 D0 = fetch_vpx(p + ivec2(-2,  0), vsz);
    vec3 D  = fetch_vpx(p + ivec2(-1,  0), vsz);
    vec3 E  = fetch_vpx(p + ivec2( 0,  0), vsz);
    vec3 F  = fetch_vpx(p + ivec2( 1,  0), vsz);
    vec3 F4 = fetch_vpx(p + ivec2( 2,  0), vsz);

    vec3 G0 = fetch_vpx(p + ivec2(-2,  1), vsz);
    vec3 G  = fetch_vpx(p + ivec2(-1,  1), vsz);
    vec3 H  = fetch_vpx(p + ivec2( 0,  1), vsz);
    vec3 I  = fetch_vpx(p + ivec2( 1,  1), vsz);
    vec3 I4 = fetch_vpx(p + ivec2( 2,  1), vsz);

    vec3 G5 = fetch_vpx(p + ivec2(-1,  2), vsz);
    vec3 H5 = fetch_vpx(p + ivec2( 0,  2), vsz);
    vec3 I5 = fetch_vpx(p + ivec2( 1,  2), vsz);

    vec3 res = E;
    vec3 P0, P1, P2, P3;
    vec3 Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8;
    vec2 qf;

    if (fp.x >= 0.5 && fp.y >= 0.5) {
        qf = vec2(fp.x - 0.5, fp.y - 0.5);
        P0 = E; P1 = F; P2 = H; P3 = I;
        Q1 = C; Q2 = G; Q3 = F4; Q4 = I4; Q5 = H5; Q6 = I5; Q7 = B; Q8 = D;
    } else if (fp.x >= 0.5 && fp.y < 0.5) {
        qf = vec2(0.5 - fp.y, fp.x - 0.5);
        P0 = E; P1 = B; P2 = F; P3 = C;
        Q1 = A; Q2 = I; Q3 = B1; Q4 = C1; Q5 = F4; Q6 = C4; Q7 = D; Q8 = H;
    } else if (fp.x < 0.5 && fp.y < 0.5) {
        qf = vec2(0.5 - fp.x, 0.5 - fp.y);
        P0 = E; P1 = D; P2 = B; P3 = A;
        Q1 = G; Q2 = C; Q3 = D0; Q4 = A0; Q5 = B1; Q6 = A1; Q7 = H; Q8 = F;
    } else {
        qf = vec2(fp.y - 0.5, 0.5 - fp.x);
        P0 = E; P1 = H; P2 = D; P3 = G;
        Q1 = I; Q2 = A; Q3 = H5; Q4 = G5; Q5 = D0; Q6 = G0; Q7 = F; Q8 = B;
    }

    float e_val = df(P0, Q1) + df(P0, Q2) + df(P3, Q6) + df(P3, Q4) + 4.0 * df(P1, P2);
    float i_val = df(P2, Q8) + df(P2, Q5) + df(P1, Q3) + df(P1, Q7) + 4.0 * df(P0, P3);

    bool edr = (e_val < i_val) && (!eq(P0, P1) && !eq(P0, P2));
    if (edr) {
        bool edr_left = (coef * df(P1, Q1) <= df(P2, Q2)) && !eq(P0, Q2) && !eq(P1, Q7);
        bool edr_up   = (coef * df(P2, Q2) <= df(P1, Q1)) && !eq(P0, Q1) && !eq(P2, Q8);
        vec3 px = (df(P0, P1) <= df(P0, P2)) ? P1 : P2;

        float px_w = max(length(vsz / u_size), 0.12);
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

#ifndef OGD_TOUCH_LAYOUT_H
#define OGD_TOUCH_LAYOUT_H

#include <math.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum {
    OGD_TB_A = 0,
    OGD_TB_B,
    OGD_TB_X,
    OGD_TB_Y,
    OGD_TB_LB,
    OGD_TB_LT,
    OGD_TB_RB,
    OGD_TB_RT,
    OGD_TB_DUP,
    OGD_TB_DDOWN,
    OGD_TB_DLEFT,
    OGD_TB_DRIGHT,
    OGD_TB_BACK,
    OGD_TB_START,
    OGD_TB_L3,
    OGD_TB_R3,
    OGD_TB_COUNT = 16
};

enum {
    OGD_TG_STICK = 0,
    OGD_TG_FACE,
    OGD_TG_DPAD,
    OGD_TG_LSHOULDER,
    OGD_TG_RSHOULDER,
    OGD_TG_BACK,
    OGD_TG_START,
    OGD_TG_L3,
    OGD_TG_R3,
    OGD_TG_RSTICK,
    OGD_TG_COUNT = 10
};

enum {
    OGD_TSHAPE_CIRCLE = 0,
    OGD_TSHAPE_PILL   = 1,
    OGD_TSHAPE_DPAD   = 2
};

typedef struct {
    float x[OGD_TG_COUNT];
    float y[OGD_TG_COUNT];
    float s[OGD_TG_COUNT]; /* per-group size multiplier (0.65..1.50, default 1.00) */
} OgdTouchCustomLayout;

typedef struct {
    float x;
    float y;
    float r;
    float rx;
    float ry;
    int shape;
    int group;
    uint16_t xinput_bit;
    int is_lt;
    int is_rt;
    const char *label;
} OgdTouchBtnSpec;

typedef struct {
    float stick_x;
    float stick_y;
    float stick_r;
    float knob_r;
    float rstick_x;
    float rstick_y;
    float rstick_r;
    float rknob_r;
    float group_x[OGD_TG_COUNT];
    float group_y[OGD_TG_COUNT];
    float group_r[OGD_TG_COUNT];
    OgdTouchBtnSpec btns[OGD_TB_COUNT];
} OgdTouchLayout;

typedef struct {
    int active;       /* 1 if virtual pad controls are currently visible & active */
    int enabled;      /* 1 if touch controls mode is enabled (Auto w/o gamepad or Always On) */
    int user_hidden;  /* 1 if user toggled Hide Pad via on-screen quick pill */
    int rmb_armed;    /* 1 if user armed one-shot RMB right-click quick pill */
    int hover_mode;   /* 1 if user toggled Hover-only (tooltip inspect, no click) quick pill */
    int lp_active;    /* 1 if direct-touch long-press right-click ring is charging */
    float lp_nx;      /* normalized [0..1] screen position of long-press indicator */
    float lp_ny;
    float lp_progress;/* 0.0..1.0 fill progress */
    float opacity;
    float scale;
    float stick_nx;
    float stick_ny;
    float rstick_nx;
    float rstick_ny;
    uint32_t pressed_mask;
    OgdTouchCustomLayout custom;
} OgdTouchRenderState;

static inline const char *ogd_touch_group_name(int g)
{
    switch (g) {
        case OGD_TG_STICK:     return "L-Stick";
        case OGD_TG_RSTICK:    return "R-Stick";
        case OGD_TG_FACE:      return "A / B / X / Y";
        case OGD_TG_DPAD:      return "D-Pad";
        case OGD_TG_LSHOULDER: return "LB / LT";
        case OGD_TG_RSHOULDER: return "RB / RT";
        case OGD_TG_BACK:      return "INV";
        case OGD_TG_START:     return "MENU";
        case OGD_TG_L3:        return "L3";
        case OGD_TG_R3:        return "R3";
        default:               return "";
    }
}

static inline const char *ogd_touch_group_ini_key(int g)
{
    switch (g) {
        case OGD_TG_STICK:     return "touch_pos_stick";
        case OGD_TG_RSTICK:    return "touch_pos_rstick";
        case OGD_TG_FACE:      return "touch_pos_face";
        case OGD_TG_DPAD:      return "touch_pos_dpad";
        case OGD_TG_LSHOULDER: return "touch_pos_lshoulder";
        case OGD_TG_RSHOULDER: return "touch_pos_rshoulder";
        case OGD_TG_BACK:      return "touch_pos_back";
        case OGD_TG_START:     return "touch_pos_start";
        case OGD_TG_L3:        return "touch_pos_l3";
        case OGD_TG_R3:        return "touch_pos_r3";
        default:               return "";
    }
}

static inline void ogd_touch_default_custom_layout(OgdTouchCustomLayout *out)
{
    if (!out) return;
    /* Keep bottom-center HUD (skill bar, health/energy, menu icons), top-right minimap,
     * and right-side quest tracker unobstructed. */
    out->x[OGD_TG_STICK]     = 0.115f; out->y[OGD_TG_STICK]     = 0.720f;
    out->x[OGD_TG_RSTICK]    = 0.748f; out->y[OGD_TG_RSTICK]    = 0.715f;
    out->x[OGD_TG_FACE]      = 0.880f; out->y[OGD_TG_FACE]      = 0.720f;
    out->x[OGD_TG_DPAD]      = 0.258f; out->y[OGD_TG_DPAD]      = 0.760f;
    out->x[OGD_TG_LSHOULDER] = 0.115f; out->y[OGD_TG_LSHOULDER] = 0.495f;
    out->x[OGD_TG_RSHOULDER] = 0.880f; out->y[OGD_TG_RSHOULDER] = 0.495f;
    out->x[OGD_TG_BACK]      = 0.435f; out->y[OGD_TG_BACK]      = 0.058f;
    out->x[OGD_TG_START]     = 0.565f; out->y[OGD_TG_START]     = 0.058f;
    out->x[OGD_TG_L3]        = 0.245f; out->y[OGD_TG_L3]        = 0.495f;
    out->x[OGD_TG_R3]        = 0.750f; out->y[OGD_TG_R3]        = 0.495f;
    for (int i = 0; i < OGD_TG_COUNT; ++i) out->s[i] = 1.0f;
}

static inline float ogd_touch_clamp01(float v)
{
    if (v < 0.04f) return 0.04f;
    if (v > 0.96f) return 0.96f;
    return v;
}

static inline float ogd_touch_clamp_group_scale(float s)
{
    if (s <= 0.01f) return 1.0f;
    if (s < 0.65f) return 0.65f;
    if (s > 1.50f) return 1.50f;
    return s;
}

static inline void ogd_touch_set_btn(OgdTouchBtnSpec *b, float x, float y,
                                     float r, float rx, float ry, int shape, int group,
                                     uint16_t xinput_bit, int is_lt, int is_rt, const char *label)
{
    b->x = x;
    b->y = y;
    b->r = r;
    b->rx = rx;
    b->ry = ry;
    b->shape = shape;
    b->group = group;
    b->xinput_bit = xinput_bit;
    b->is_lt = is_lt;
    b->is_rt = is_rt;
    b->label = label;
}

static inline int ogd_touch_btn_hit(const OgdTouchBtnSpec *b, float px, float py)
{
    float dx = px - b->x;
    float dy = py - b->y;
    if (b->shape == OGD_TSHAPE_PILL) {
        return (fabsf(dx) <= b->rx * 1.24f && fabsf(dy) <= b->ry * 1.38f) ? 1 : 0;
    }
    float hr = b->r * 1.25f;
    return ((dx * dx + dy * dy) <= (hr * hr)) ? 1 : 0;
}

static inline void ogd_touch_compute_layout(float w, float h, float scale,
                                            const OgdTouchCustomLayout *custom,
                                            OgdTouchLayout *out)
{
    OgdTouchCustomLayout def;
    if (!custom) {
        ogd_touch_default_custom_layout(&def);
        custom = &def;
    }
    if (scale < 0.75f) scale = 0.75f;
    if (scale > 1.40f) scale = 1.40f;
    float u = h * scale;

    float u_st = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_STICK]);
    float sx = ogd_touch_clamp01(custom->x[OGD_TG_STICK]) * w;
    float sy = ogd_touch_clamp01(custom->y[OGD_TG_STICK]) * h;
    out->stick_x = sx;
    out->stick_y = sy;
    out->stick_r = 0.112f * u_st;
    out->knob_r = 0.044f * u_st;
    out->group_x[OGD_TG_STICK] = sx;
    out->group_y[OGD_TG_STICK] = sy;
    out->group_r[OGD_TG_STICK] = out->stick_r;

    float u_rst = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_RSTICK]);
    float rsx_st = ogd_touch_clamp01(custom->x[OGD_TG_RSTICK]) * w;
    float rsy_st = ogd_touch_clamp01(custom->y[OGD_TG_RSTICK]) * h;
    out->rstick_x = rsx_st;
    out->rstick_y = rsy_st;
    out->rstick_r = 0.068f * u_rst;
    out->rknob_r = 0.029f * u_rst;
    out->group_x[OGD_TG_RSTICK] = rsx_st;
    out->group_y[OGD_TG_RSTICK] = rsy_st;
    out->group_r[OGD_TG_RSTICK] = out->rstick_r;

    float u_fc = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_FACE]);
    float fx = ogd_touch_clamp01(custom->x[OGD_TG_FACE]) * w;
    float fy = ogd_touch_clamp01(custom->y[OGD_TG_FACE]) * h;
    float fo = 0.092f * u_fc;
    float fr = 0.044f * u_fc;
    out->group_x[OGD_TG_FACE] = fx;
    out->group_y[OGD_TG_FACE] = fy;
    out->group_r[OGD_TG_FACE] = fo + fr;
    ogd_touch_set_btn(&out->btns[OGD_TB_A], fx, fy + fo, fr, fr, fr, OGD_TSHAPE_CIRCLE, OGD_TG_FACE, 0x1000u, 0, 0, "A");
    ogd_touch_set_btn(&out->btns[OGD_TB_B], fx + fo, fy, fr, fr, fr, OGD_TSHAPE_CIRCLE, OGD_TG_FACE, 0x2000u, 0, 0, "B");
    ogd_touch_set_btn(&out->btns[OGD_TB_X], fx - fo, fy, fr, fr, fr, OGD_TSHAPE_CIRCLE, OGD_TG_FACE, 0x4000u, 0, 0, "X");
    ogd_touch_set_btn(&out->btns[OGD_TB_Y], fx, fy - fo, fr, fr, fr, OGD_TSHAPE_CIRCLE, OGD_TG_FACE, 0x8000u, 0, 0, "Y");

    float u_ls = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_LSHOULDER]);
    float lsr = 0.036f * u_ls;
    float lsrx = lsr * 1.48f;
    float lsry = lsr * 0.84f;
    float lsh_dx = lsrx * 1.20f;
    float lsx = ogd_touch_clamp01(custom->x[OGD_TG_LSHOULDER]) * w;
    float lsy = ogd_touch_clamp01(custom->y[OGD_TG_LSHOULDER]) * h;
    out->group_x[OGD_TG_LSHOULDER] = lsx;
    out->group_y[OGD_TG_LSHOULDER] = lsy;
    out->group_r[OGD_TG_LSHOULDER] = lsh_dx + lsrx;
    ogd_touch_set_btn(&out->btns[OGD_TB_LB], lsx - lsh_dx, lsy, lsr, lsrx, lsry, OGD_TSHAPE_PILL, OGD_TG_LSHOULDER, 0x0100u, 0, 0, "LB");
    ogd_touch_set_btn(&out->btns[OGD_TB_LT], lsx + lsh_dx, lsy, lsr, lsrx, lsry, OGD_TSHAPE_PILL, OGD_TG_LSHOULDER, 0u, 1, 0, "LT");

    float u_rs = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_RSHOULDER]);
    float rsr = 0.036f * u_rs;
    float rsrx = rsr * 1.48f;
    float rsry = rsr * 0.84f;
    float rsh_dx = rsrx * 1.20f;
    float rsx = ogd_touch_clamp01(custom->x[OGD_TG_RSHOULDER]) * w;
    float rsy = ogd_touch_clamp01(custom->y[OGD_TG_RSHOULDER]) * h;
    out->group_x[OGD_TG_RSHOULDER] = rsx;
    out->group_y[OGD_TG_RSHOULDER] = rsy;
    out->group_r[OGD_TG_RSHOULDER] = rsh_dx + rsrx;
    ogd_touch_set_btn(&out->btns[OGD_TB_RB], rsx - rsh_dx, rsy, rsr, rsrx, rsry, OGD_TSHAPE_PILL, OGD_TG_RSHOULDER, 0x0200u, 0, 0, "RB");
    ogd_touch_set_btn(&out->btns[OGD_TB_RT], rsx + rsh_dx, rsy, rsr, rsrx, rsry, OGD_TSHAPE_PILL, OGD_TG_RSHOULDER, 0u, 0, 1, "RT");

    float u_dp = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_DPAD]);
    float dx = ogd_touch_clamp01(custom->x[OGD_TG_DPAD]) * w;
    float dy = ogd_touch_clamp01(custom->y[OGD_TG_DPAD]) * h;
    float doff = 0.056f * u_dp;
    float dr = 0.029f * u_dp;
    out->group_x[OGD_TG_DPAD] = dx;
    out->group_y[OGD_TG_DPAD] = dy;
    out->group_r[OGD_TG_DPAD] = doff + dr;
    ogd_touch_set_btn(&out->btns[OGD_TB_DUP],    dx, dy - doff, dr, dr, dr, OGD_TSHAPE_DPAD, OGD_TG_DPAD, 0x0001u, 0, 0, "^");
    ogd_touch_set_btn(&out->btns[OGD_TB_DDOWN],  dx, dy + doff, dr, dr, dr, OGD_TSHAPE_DPAD, OGD_TG_DPAD, 0x0002u, 0, 0, "v");
    ogd_touch_set_btn(&out->btns[OGD_TB_DLEFT],  dx - doff, dy, dr, dr, dr, OGD_TSHAPE_DPAD, OGD_TG_DPAD, 0x0004u, 0, 0, "<");
    ogd_touch_set_btn(&out->btns[OGD_TB_DRIGHT], dx + doff, dy, dr, dr, dr, OGD_TSHAPE_DPAD, OGD_TG_DPAD, 0x0008u, 0, 0, ">");

    float u_bk = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_BACK]);
    float bkr = 0.030f * u_bk;
    float bkrx = bkr * 1.65f;
    float bkry = bkr * 0.82f;
    float bx = ogd_touch_clamp01(custom->x[OGD_TG_BACK]) * w;
    float by = ogd_touch_clamp01(custom->y[OGD_TG_BACK]) * h;
    out->group_x[OGD_TG_BACK] = bx;
    out->group_y[OGD_TG_BACK] = by;
    out->group_r[OGD_TG_BACK] = bkrx;
    ogd_touch_set_btn(&out->btns[OGD_TB_BACK], bx, by, bkr, bkrx, bkry, OGD_TSHAPE_PILL, OGD_TG_BACK, 0x0020u, 0, 0, "INV");

    float u_st2 = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_START]);
    float str = 0.030f * u_st2;
    float strx = str * 1.65f;
    float stry = str * 0.82f;
    float stx = ogd_touch_clamp01(custom->x[OGD_TG_START]) * w;
    float sty = ogd_touch_clamp01(custom->y[OGD_TG_START]) * h;
    out->group_x[OGD_TG_START] = stx;
    out->group_y[OGD_TG_START] = sty;
    out->group_r[OGD_TG_START] = strx;
    ogd_touch_set_btn(&out->btns[OGD_TB_START], stx, sty, str, strx, stry, OGD_TSHAPE_PILL, OGD_TG_START, 0x0010u, 0, 0, "MENU");

    float u_l3 = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_L3]);
    float l3r = 0.036f * 0.85f * u_l3;
    float l3rx = l3r * 1.38f;
    float l3ry = l3r * 0.84f;
    float l3x = ogd_touch_clamp01(custom->x[OGD_TG_L3]) * w;
    float l3y = ogd_touch_clamp01(custom->y[OGD_TG_L3]) * h;
    out->group_x[OGD_TG_L3] = l3x;
    out->group_y[OGD_TG_L3] = l3y;
    out->group_r[OGD_TG_L3] = l3rx;
    ogd_touch_set_btn(&out->btns[OGD_TB_L3], l3x, l3y, l3r, l3rx, l3ry, OGD_TSHAPE_PILL, OGD_TG_L3, 0x0040u, 0, 0, "L3");

    float u_r3 = u * ogd_touch_clamp_group_scale(custom->s[OGD_TG_R3]);
    float r3r = 0.036f * 0.85f * u_r3;
    float r3rx = r3r * 1.38f;
    float r3ry = r3r * 0.84f;
    float r3x = ogd_touch_clamp01(custom->x[OGD_TG_R3]) * w;
    float r3y = ogd_touch_clamp01(custom->y[OGD_TG_R3]) * h;
    out->group_x[OGD_TG_R3] = r3x;
    out->group_y[OGD_TG_R3] = r3y;
    out->group_r[OGD_TG_R3] = r3rx;
    ogd_touch_set_btn(&out->btns[OGD_TB_R3], r3x, r3y, r3r, r3rx, r3ry, OGD_TSHAPE_PILL, OGD_TG_R3, 0x0080u, 0, 0, "R3");
}

#ifdef __cplusplus
}
#endif

#endif

//! Built-in icon glyphs as stroked line art.
//!
//! Every glyph is authored once on a 24x24 grid (content kept inside roughly
//! 3..21) and drawn by one renderer with a uniform, round-capped stroke, so the
//! whole set shares a single visual weight. Strokes are anti-aliased capsules
//! (`push_line_segment`) and ring arcs (`inst_loading_spinner`).

use super::{inst_loading_spinner, inst_radii, push_line_segment, RectInstance};
use crate::theme::Color;

/// Glyph grid size in design units.
const GRID: f32 = 24.0;
/// Share of the icon rect's short side covered by the 24-unit grid. Glyph
/// content spans ~18 units, so the visible mark fills ~60% of the rect,
/// matching the footprint of the previous built-in icons.
const GRID_FILL: f32 = 0.8;
/// Visual stroke weight in design units.
const STROKE_UNITS: f32 = 1.75;
/// Thinnest visual stroke in logical pixels, so small icons never fade out.
const MIN_STROKE_LP: f32 = 1.25;
/// Every primitive anti-aliases over 1 device pixel *outside* its geometry
/// (`1 - sdf` coverage), so a stroke reads about this much wider than drawn.
const AA_SPREAD_PX: f32 = 1.0;
/// Smallest geometric stroke; matches the line shader's floor.
const MIN_GEOMETRIC_STROKE_PX: f32 = 0.25;

/// Geometric stroke width (device px) that reads as `STROKE_UNITS` at `scale`.
fn geometric_stroke(scale: f32, sf: f32) -> f32 {
    let visual = (STROKE_UNITS * scale).max(MIN_STROKE_LP * sf);
    (visual - AA_SPREAD_PX).max(MIN_GEOMETRIC_STROKE_PX)
}

#[derive(Clone, Copy)]
enum Op {
    /// Open or closed polyline.
    Line(&'static [(f32, f32)], bool),
    /// Circle outline: center, radius.
    Circle((f32, f32), f32),
    /// Arc: center, radius, start angle and sweep in degrees. Angles follow
    /// screen space (y down): 0 = right, 90 = down; positive sweep is clockwise.
    Arc((f32, f32), f32, f32, f32),
    /// Filled dot: center, radius.
    Dot((f32, f32), f32),
    /// Rounded rectangle outline: x, y, width, height, corner radius.
    RoundRect(f32, f32, f32, f32, f32),
}

use Op::*;

/// Gear outline: 8 teeth, generated once into a static closed polyline.
fn gear_outline() -> &'static [(f32, f32)] {
    static GEAR: std::sync::OnceLock<Vec<(f32, f32)>> = std::sync::OnceLock::new();
    GEAR.get_or_init(|| {
        let mut points = Vec::with_capacity(32);
        for tooth in 0..8 {
            let center = tooth as f32 * 45.0;
            for (offset, radius) in [(-13.0, 6.9), (-7.0, 9.2), (7.0, 9.2), (13.0, 6.9)] {
                let angle = (center + offset).to_radians();
                points.push((12.0 + radius * angle.cos(), 12.0 + radius * angle.sin()));
            }
        }
        points
    })
}

fn glyph(name: &str) -> Option<Vec<Op>> {
    Some(match name {
        "add" => vec![
            Line(&[(5.0, 12.0), (19.0, 12.0)], false),
            Line(&[(12.0, 5.0), (12.0, 19.0)], false),
        ],
        "minus" => vec![Line(&[(5.0, 12.0), (19.0, 12.0)], false)],
        "close" => vec![
            Line(&[(6.0, 6.0), (18.0, 18.0)], false),
            Line(&[(18.0, 6.0), (6.0, 18.0)], false),
        ],
        "check" => vec![Line(&[(5.0, 12.5), (9.75, 17.25), (19.0, 7.0)], false)],
        "more" => vec![
            Dot((5.5, 12.0), 1.45),
            Dot((12.0, 12.0), 1.45),
            Dot((18.5, 12.0), 1.45),
        ],
        "menu" => vec![
            Line(&[(4.0, 6.5), (20.0, 6.5)], false),
            Line(&[(4.0, 12.0), (20.0, 12.0)], false),
            Line(&[(4.0, 17.5), (20.0, 17.5)], false),
        ],
        "list" => vec![
            Dot((4.75, 6.5), 1.2),
            Dot((4.75, 12.0), 1.2),
            Dot((4.75, 17.5), 1.2),
            Line(&[(9.0, 6.5), (20.0, 6.5)], false),
            Line(&[(9.0, 12.0), (20.0, 12.0)], false),
            Line(&[(9.0, 17.5), (20.0, 17.5)], false),
        ],
        "search" => vec![
            Circle((10.75, 10.75), 6.25),
            Line(&[(15.5, 15.5), (20.0, 20.0)], false),
        ],
        "home" => vec![
            Line(&[(3.5, 11.0), (12.0, 4.0), (20.5, 11.0)], false),
            Line(
                &[(6.0, 9.25), (6.0, 20.0), (18.0, 20.0), (18.0, 9.25)],
                false,
            ),
            Line(
                &[(10.0, 20.0), (10.0, 14.5), (14.0, 14.5), (14.0, 20.0)],
                false,
            ),
        ],
        "info" => vec![
            Circle((12.0, 12.0), 9.0),
            Line(&[(12.0, 11.0), (12.0, 16.5)], false),
            Dot((12.0, 7.75), 1.2),
        ],
        "help" => vec![
            Circle((12.0, 12.0), 9.0),
            Arc((12.0, 9.5), 2.75, 180.0, 270.0),
            Line(&[(12.0, 12.25), (12.0, 13.75)], false),
            Dot((12.0, 16.75), 1.2),
        ],
        "warning" => vec![
            Line(&[(12.0, 3.75), (21.25, 19.75), (2.75, 19.75)], true),
            Line(&[(12.0, 9.5), (12.0, 13.75)], false),
            Dot((12.0, 16.75), 1.2),
        ],
        "lock" => vec![
            RoundRect(5.0, 11.0, 14.0, 10.0, 2.0),
            Line(&[(8.0, 11.0), (8.0, 7.5)], false),
            Arc((12.0, 7.5), 4.0, 180.0, 180.0),
            Line(&[(16.0, 7.5), (16.0, 11.0)], false),
        ],
        "unlock" => vec![
            RoundRect(5.0, 11.0, 14.0, 10.0, 2.0),
            Line(&[(8.0, 11.0), (8.0, 7.5)], false),
            Arc((12.0, 7.5), 4.0, 180.0, 160.0),
        ],
        "eye" => vec![
            Arc((12.0, 18.5), 11.0, 215.0, 110.0),
            Arc((12.0, 5.5), 11.0, 35.0, 110.0),
            Circle((12.0, 12.0), 3.0),
        ],
        "eye-off" => vec![
            Arc((12.0, 18.5), 11.0, 215.0, 110.0),
            Arc((12.0, 5.5), 11.0, 35.0, 110.0),
            Circle((12.0, 12.0), 3.0),
            Line(&[(4.0, 4.0), (20.0, 20.0)], false),
        ],
        "file" => vec![
            Line(
                &[
                    (6.0, 3.0),
                    (14.0, 3.0),
                    (19.0, 8.0),
                    (19.0, 21.0),
                    (6.0, 21.0),
                ],
                true,
            ),
            Line(&[(14.0, 3.0), (14.0, 8.0), (19.0, 8.0)], false),
        ],
        "folder" => vec![Line(
            &[
                (3.0, 6.0),
                (9.0, 6.0),
                (11.0, 8.5),
                (21.0, 8.5),
                (21.0, 19.0),
                (3.0, 19.0),
            ],
            true,
        )],
        "copy" => vec![
            RoundRect(8.0, 8.0, 12.0, 12.0, 2.0),
            Line(
                &[
                    (16.0, 8.0),
                    (16.0, 4.0),
                    (4.0, 4.0),
                    (4.0, 16.0),
                    (8.0, 16.0),
                ],
                false,
            ),
        ],
        "save" => vec![
            RoundRect(4.0, 4.0, 16.0, 16.0, 2.0),
            Line(&[(8.0, 4.0), (8.0, 8.5), (15.0, 8.5), (15.0, 4.0)], false),
            Line(
                &[(7.5, 20.0), (7.5, 14.0), (16.5, 14.0), (16.5, 20.0)],
                false,
            ),
        ],
        "download" => vec![
            Line(&[(12.0, 3.5), (12.0, 14.5)], false),
            Line(&[(7.5, 10.0), (12.0, 14.5), (16.5, 10.0)], false),
            Line(
                &[(4.0, 15.5), (4.0, 20.0), (20.0, 20.0), (20.0, 15.5)],
                false,
            ),
        ],
        "upload" => vec![
            Line(&[(12.0, 14.5), (12.0, 3.5)], false),
            Line(&[(7.5, 8.0), (12.0, 3.5), (16.5, 8.0)], false),
            Line(
                &[(4.0, 15.5), (4.0, 20.0), (20.0, 20.0), (20.0, 15.5)],
                false,
            ),
        ],
        "refresh" => vec![
            Arc((12.0, 12.0), 7.5, -30.0, 300.0),
            Line(&[(9.5, 2.0), (12.25, 4.5), (9.5, 7.0)], false),
        ],
        "undo" => vec![
            Line(&[(8.5, 4.5), (4.0, 9.0), (8.5, 13.5)], false),
            Line(&[(4.0, 9.0), (14.5, 9.0)], false),
            Arc((14.5, 14.25), 5.25, 270.0, 180.0),
            Line(&[(14.5, 19.5), (9.0, 19.5)], false),
        ],
        "redo" => vec![
            Line(&[(15.5, 4.5), (20.0, 9.0), (15.5, 13.5)], false),
            Line(&[(20.0, 9.0), (9.5, 9.0)], false),
            Arc((9.5, 14.25), 5.25, 90.0, 180.0),
            Line(&[(9.5, 19.5), (15.0, 19.5)], false),
        ],
        "settings" => vec![Line(gear_outline(), true), Circle((12.0, 12.0), 3.0)],
        "filter" => vec![Line(
            &[
                (3.5, 5.0),
                (20.5, 5.0),
                (14.0, 12.5),
                (14.0, 19.0),
                (10.0, 21.0),
                (10.0, 12.5),
            ],
            true,
        )],
        "sort" => vec![
            Line(&[(8.0, 19.0), (8.0, 5.0)], false),
            Line(&[(4.5, 8.5), (8.0, 5.0), (11.5, 8.5)], false),
            Line(&[(16.0, 5.0), (16.0, 19.0)], false),
            Line(&[(12.5, 15.5), (16.0, 19.0), (19.5, 15.5)], false),
        ],
        "play" => vec![Line(&[(7.5, 4.75), (19.0, 12.0), (7.5, 19.25)], true)],
        "pause" => vec![
            RoundRect(6.5, 5.0, 3.5, 14.0, 1.0),
            RoundRect(14.0, 5.0, 3.5, 14.0, 1.0),
        ],
        "stop" => vec![RoundRect(5.5, 5.5, 13.0, 13.0, 2.0)],
        "edit" => vec![
            Line(
                &[
                    (15.5, 4.5),
                    (19.5, 8.5),
                    (8.5, 19.5),
                    (4.5, 19.5),
                    (4.5, 15.5),
                ],
                true,
            ),
            Line(&[(13.0, 7.0), (17.0, 11.0)], false),
        ],
        "grid" => vec![
            RoundRect(4.0, 4.0, 16.0, 16.0, 2.0),
            Line(&[(12.0, 4.0), (12.0, 20.0)], false),
            Line(&[(4.0, 12.0), (20.0, 12.0)], false),
        ],
        "axes" => vec![
            Line(&[(4.0, 3.5), (4.0, 20.0), (20.5, 20.0)], false),
            Line(
                &[(7.5, 15.5), (11.5, 10.5), (14.5, 13.0), (19.0, 7.0)],
                false,
            ),
        ],
        "fit" => vec![
            Line(&[(4.0, 9.0), (4.0, 4.0), (9.0, 4.0)], false),
            Line(&[(15.0, 4.0), (20.0, 4.0), (20.0, 9.0)], false),
            Line(&[(20.0, 15.0), (20.0, 20.0), (15.0, 20.0)], false),
            Line(&[(9.0, 20.0), (4.0, 20.0), (4.0, 15.0)], false),
        ],
        "pan" | "move" => vec![
            Line(&[(12.0, 3.0), (12.0, 21.0)], false),
            Line(&[(3.0, 12.0), (21.0, 12.0)], false),
            Line(&[(9.5, 5.5), (12.0, 3.0), (14.5, 5.5)], false),
            Line(&[(9.5, 18.5), (12.0, 21.0), (14.5, 18.5)], false),
            Line(&[(5.5, 9.5), (3.0, 12.0), (5.5, 14.5)], false),
            Line(&[(18.5, 9.5), (21.0, 12.0), (18.5, 14.5)], false),
        ],
        _ => return None,
    })
}

/// Draw a built-in glyph centered in `rect`. Returns `false` for unknown names
/// so the caller can fall back.
pub(super) fn emit_builtin_icon(
    out: &mut Vec<RectInstance>,
    name: &str,
    rect: [f32; 4],
    color: Color,
    sf: f32,
) -> bool {
    let Some(ops) = glyph(name) else {
        return false;
    };
    let side = rect[2].min(rect[3]) * GRID_FILL;
    let scale = side / GRID;
    // Snap the grid origin to whole device pixels so the many integer-unit
    // vertical and horizontal strokes land consistently.
    let origin_x = (rect[0] + (rect[2] - side) * 0.5).round();
    let origin_y = (rect[1] + (rect[3] - side) * 0.5).round();
    let stroke = geometric_stroke(scale, sf);
    let at = |(x, y): (f32, f32)| [origin_x + x * scale, origin_y + y * scale];

    for op in ops {
        match op {
            Line(points, closed) => {
                emit_polyline(out, points.iter().map(|p| at(*p)), closed, stroke, color)
            }
            Circle(center, radius) => {
                emit_arc(out, at(center), radius * scale, 0.0, 360.0, stroke, color);
            }
            Arc(center, radius, start, sweep) => {
                emit_arc(out, at(center), radius * scale, start, sweep, stroke, color);
            }
            Dot(center, radius) => {
                // Visual radius, never thinner than the strokes beside it,
                // minus the half-pixel the anti-aliasing adds around it.
                let visual = (radius * scale).max((stroke + AA_SPREAD_PX) * 0.62);
                let r = (visual - AA_SPREAD_PX * 0.5).max(MIN_GEOMETRIC_STROKE_PX);
                let [cx, cy] = at(center);
                out.push(inst_radii(
                    [cx - r, cy - r, r * 2.0, r * 2.0],
                    color,
                    [r; 4],
                ));
            }
            RoundRect(x, y, w, h, r) => {
                // One closed polyline with short corner segments: tiny ring arcs
                // render lumpy at icon sizes, and separate pieces overlap caps.
                emit_polyline(
                    out,
                    round_rect_outline(x, y, w, h, r).into_iter().map(at),
                    true,
                    stroke,
                    color,
                );
            }
        }
    }
    true
}

fn emit_polyline(
    out: &mut Vec<RectInstance>,
    points: impl Iterator<Item = [f32; 2]>,
    closed: bool,
    stroke: f32,
    color: Color,
) {
    let points: Vec<[f32; 2]> = points.collect();
    for pair in points.windows(2) {
        push_line_segment(out, pair[0], pair[1], stroke, color);
    }
    if closed && points.len() >= 3 {
        push_line_segment(out, points[points.len() - 1], points[0], stroke, color);
    }
}

/// Points around a rounded rectangle, corners approximated by short segments.
fn round_rect_outline(x: f32, y: f32, w: f32, h: f32, r: f32) -> Vec<(f32, f32)> {
    const CORNER_STEPS: usize = 4;
    let r = r.min(w * 0.5).min(h * 0.5).max(0.0);
    // Corner centers in clockwise order, each with the angle its arc starts at.
    let corners = [
        ((x + w - r, y + r), 270.0_f32),
        ((x + w - r, y + h - r), 0.0),
        ((x + r, y + h - r), 90.0),
        ((x + r, y + r), 180.0),
    ];
    let mut points = Vec::with_capacity(4 * (CORNER_STEPS + 1));
    for ((cx, cy), start) in corners {
        for step in 0..=CORNER_STEPS {
            let a = (start + 90.0 * step as f32 / CORNER_STEPS as f32).to_radians();
            points.push((cx + r * a.cos(), cy + r * a.sin()));
        }
    }
    points
}

/// Stroke an arc (or full circle) centered on `radius`, with round end caps.
fn emit_arc(
    out: &mut Vec<RectInstance>,
    center: [f32; 2],
    radius: f32,
    start_deg: f32,
    sweep_deg: f32,
    stroke: f32,
    color: Color,
) {
    let outer = radius + stroke * 0.5;
    let inner_ratio = ((radius - stroke * 0.5) / outer).max(0.0);
    let full = sweep_deg.abs() >= 359.9;
    let (start, sweep) = if sweep_deg < 0.0 {
        (start_deg + sweep_deg, -sweep_deg)
    } else {
        (start_deg, sweep_deg)
    };
    out.push(inst_loading_spinner(
        [
            center[0] - outer,
            center[1] - outer,
            outer * 2.0,
            outer * 2.0,
        ],
        [0.0, 0.0, 0.0, 0.0],
        color,
        start.to_radians(),
        if full {
            std::f32::consts::TAU
        } else {
            sweep.to_radians()
        },
        inner_ratio,
        1.0,
    ));
    if !full {
        for angle in [start, start + sweep] {
            let a = angle.to_radians();
            let p = [center[0] + radius * a.cos(), center[1] + radius * a.sin()];
            let r = stroke * 0.5;
            out.push(inst_radii(
                [p[0] - r, p[1] - r, stroke, stroke],
                color,
                [r; 4],
            ));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const ALL: [&str; 37] = [
        "add", "axes", "check", "close", "copy", "download", "edit", "eye", "eye-off", "file",
        "filter", "fit", "folder", "grid", "help", "home", "info", "list", "lock", "menu", "minus",
        "more", "pan", "move", "pause", "play", "redo", "refresh", "save", "search", "settings",
        "sort", "stop", "undo", "unlock", "upload", "warning",
    ];

    fn bounds(instances: &[RectInstance]) -> [f32; 4] {
        let mut b = [
            f32::INFINITY,
            f32::INFINITY,
            f32::NEG_INFINITY,
            f32::NEG_INFINITY,
        ];
        // A partial arc's quad spans its whole circle even though only the arc
        // is painted (e.g. the eye's large-radius lids); its round end caps are
        // separate dot instances and are still checked.
        let partial_arc =
            |i: &&RectInstance| i.params[3] == 4.0 && i.paint[2] < std::f32::consts::TAU - 1e-3;
        for i in instances.iter().filter(|i| !partial_arc(i)) {
            b[0] = b[0].min(i.rect[0]);
            b[1] = b[1].min(i.rect[1]);
            b[2] = b[2].max(i.rect[0] + i.rect[2]);
            b[3] = b[3].max(i.rect[1] + i.rect[3]);
        }
        b
    }

    #[test]
    fn every_builtin_icon_has_a_glyph_that_stays_inside_its_rect() {
        let rect = [10.0, 20.0, 32.0, 32.0];
        for name in ALL {
            let mut out = Vec::new();
            assert!(
                emit_builtin_icon(&mut out, name, rect, [1.0; 4], 1.0),
                "{name} has no glyph"
            );
            assert!(!out.is_empty(), "{name} drew nothing");
            let [l, t, r, b] = bounds(&out);
            // Rotated segments report their unrotated box, so allow a small margin.
            assert!(
                l >= rect[0] - 2.0
                    && t >= rect[1] - 2.0
                    && r <= rect[0] + rect[2] + 2.0
                    && b <= rect[1] + rect[3] + 2.0,
                "{name} escapes its rect: {:?}",
                [l, t, r, b]
            );
        }
    }

    #[test]
    fn icons_use_one_thin_stroke_weight_that_scales_with_size() {
        let mut small = Vec::new();
        emit_builtin_icon(&mut small, "minus", [0.0, 0.0, 18.0, 18.0], [1.0; 4], 1.0);
        let mut large = Vec::new();
        emit_builtin_icon(&mut large, "minus", [0.0, 0.0, 48.0, 48.0], [1.0; 4], 1.0);
        // A horizontal segment's height is the stroke width.
        // A horizontal segment's height is its geometric stroke; it reads
        // AA_SPREAD_PX wider on screen.
        let small_visual = small[0].rect[3] + AA_SPREAD_PX;
        let large_visual = large[0].rect[3] + AA_SPREAD_PX;
        assert!(
            (small_visual - MIN_STROKE_LP).abs() < 0.01,
            "small icons clamp to the minimum stroke: {small_visual}"
        );
        assert!((large_visual - 48.0 * GRID_FILL / GRID * STROKE_UNITS).abs() < 0.01);
        assert!(
            large_visual < 3.0,
            "strokes stay light at large sizes: {large_visual}"
        );
    }

    #[test]
    fn unknown_icon_names_fall_back_to_the_caller() {
        let mut out = Vec::new();
        assert!(!emit_builtin_icon(
            &mut out,
            "does-not-exist",
            [0.0, 0.0, 24.0, 24.0],
            [1.0; 4],
            1.0
        ));
        assert!(out.is_empty());
    }
}
